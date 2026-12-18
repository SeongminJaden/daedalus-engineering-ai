"""Bind a source-derived bushing collision layer to an unchanged visual workcell."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_probe_tilt import bushing_name
from scripts.workcell_comparison import ROOT, ROSTER, load, placement_checks


def build(source):
    # Source geometry is already expressed in the common metre frame.
    scene = trimesh.Scene()
    prototype = "bushing-0-0"
    mesh = source.geometry[prototype]
    scene.add_geometry(trimesh.Trimesh(vertices=mesh.vertices.copy(), faces=mesh.faces.copy(), process=False),
                       node_name=prototype, geom_name=prototype)
    for name in sorted(ROSTER - {prototype}):
        other = source.geometry[name]
        if not np.array_equal(mesh.faces, other.faces):
            raise ValueError("Incompatible collision topology")
        delta = other.vertices - mesh.vertices
        offset = delta.mean(axis=0)
        if np.linalg.norm(delta-offset, axis=1).max() > 1e-7:
            raise ValueError("Source placement is not a translated prototype")
        scene.graph.update(frame_to=name, matrix=trimesh.transformations.translation_matrix(offset),
                           geometry=prototype)
    return scene.export(file_type="glb", include_normals=False)


def summarize(scene, centers):
    names = [n for n in scene.graph.nodes_geometry if n.startswith("bushing-")]
    if set(names) != ROSTER:
        raise ValueError("Expected all 36 named visual or collision nodes")
    checks = placement_checks(scene, centers)
    if checks["status"] != "measured":
        raise ValueError(f"Cannot register bushing layer: {checks['status']}")
    gaps = checks.pop("radial_gap_um")
    return dict(**checks, min_radial_gap_um=min(gaps.values()))


def compare(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    ref = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    digest = sha256(visual).hexdigest()
    archived = digest == ref["export"]["sha256"]
    if sha256(source).hexdigest() != ref["source"]["sha256"] or not (archived or candidate):
        raise ValueError("Unexpected job 400 digest")
    original = load(source)
    centers = {name:original.geometry[name].bounds.mean(axis=0) for name in sorted(ROSTER)}
    scene = load(visual)
    observed = summarize(scene, centers)
    predicted = {bushing_name(m):m.bounds.mean(axis=0) for m in scene.dump() if bushing_name(m) in ROSTER}
    offsets = [1e6*np.linalg.norm((predicted[n]-centers[n])[[0, 2]]) for n in centers]
    blob = build(original)
    decoded = load(blob)
    collision = summarize(decoded, centers)
    retargeted = summarize(decoded, predicted)
    if collision["closed_and_clear"] != len(ROSTER) or len(decoded.geometry) != 1:
        raise ValueError("Collision layer failed after export")
    report = dict(schema="daedalus.workcell_collision_layer.v1", source_sha256=ref["source"]["sha256"],
                  visual_sha256=digest, matches_web_400=archived, collision_sha256=sha256(blob).hexdigest(),
                  visual_bytes=len(visual), collision_bytes=len(blob), combined_bytes=len(blob)+len(visual),
                  stored_collision_triangles=len(next(iter(decoded.geometry.values())).faces),
                  pin_diameter_mm=19.96, placement_review_mm=1., visual=observed, collision=collision,
                  max_visual_center_shift_xz_um=float(max(offsets)), collision_at_visual_box_axes=retargeted,
                  scope="Static bushing checks only. Bind collision nodes by name in the source frame. "
                        "Disable visual bushing contacts and preserve nonconvex bores.")
    return report, blob


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    report, data = compare(args.visual.read_bytes(), candidate=args.candidate)
    if args.save:
        with args.save.open("xb") as out:
            out.write(data)
    print(json.dumps(report, indent=2, allow_nan=False))
