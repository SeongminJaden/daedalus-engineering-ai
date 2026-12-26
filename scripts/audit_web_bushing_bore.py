"""Measure a named workcell bushing bore against a fixed synthetic pin gauge."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import export_web_channel_candidate as export
from scripts.audit_workcell_topology import topology
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_animated_slide import encode, parse

NODE = "bushing-3-8"
DEPTH_OFFSETS_M = (-.015, 0., .015)
GAUGE_RADIUS_MM = 9.75
RADIAL_TOLERANCE_MM = .1


def mesh(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    if NODE not in scene.graph.nodes_geometry:
        raise ValueError("Missing registered bushing")
    transform, geom = scene.graph[NODE]
    return scene.geometry[geom].copy().apply_transform(transform)


def shrunken_control(blob, center):
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == NODE]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
        raise ValueError("Expected an untransformed leaf node")
    node["scale"] = [.95, 1., .95]
    node["translation"] = [float(center[0]*.05), 0., float(center[2]*.05)]
    return encode(doc, data)


def sample(m, center):
    rows = []
    for depth in DEPTH_OFFSETS_M:
        origin = center + [0., depth, 0.]
        for i in range(16):
            angle = i * 2 * np.pi / 16
            direction = np.array([np.cos(angle), 0., np.sin(angle)])
            hit = first_hit(m.triangles, origin, direction)
            rows.append(None if not np.isfinite(hit) else float(hit*1000))
    return rows


def audit(supplied=None):
    reference, manifest = export.candidate()
    supplied = reference if supplied is None else supplied
    if len(supplied) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size budget")
    a = mesh(reference)
    center = a.bounds.mean(axis=0)
    b = mesh(supplied)
    ra, rb = sample(a, center), sample(b, center)
    rows = []
    for i, (x, y) in enumerate(zip(ra, rb, strict=True)):
        rows.append(dict(depth_m=DEPTH_OFFSETS_M[i//16], angle_deg=(i%16)*22.5,
                         reference_radius_mm=x, supplied_radius_mm=y,
                         clearance_mm=None if y is None else y-GAUGE_RADIUS_MM,
                         error_mm=None if x is None or y is None else abs(x-y)))
    complete = all(r["error_mm"] is not None for r in rows)
    worst = max(r["error_mm"] for r in rows) if complete else None
    clearance = min(r["clearance_mm"] for r in rows) if complete else None
    return dict(schema="daedalus.web_bushing_bore.v1", reference_sha256=manifest["glb_sha256"],
                supplied_sha256=export.spacing.digest(supplied), node=NODE, gauge_radius_mm=GAUGE_RADIUS_MM,
                reference_topology=topology(a), supplied_topology=topology(b),
                max_radial_error_mm=worst, minimum_sampled_clearance_mm=clearance,
                status="unresolved" if not complete else "within_screen" if
                worst <= RADIAL_TOLERANCE_MM and clearance >= 0 else "outside_screen",
                rows=rows, scope="Fixed reference-axis radial rays at three depths. "
                "The pin gauge is illustrative. No continuous insertion, solid containment or WEB result is measured.")


def controls():
    reference, _ = export.candidate()
    center = mesh(reference).bounds.mean(axis=0)
    return dict(schema="daedalus.web_bushing_bore_controls.v1", identity=audit(reference),
                radial_shrink=audit(shrunken_control(reference, center)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
