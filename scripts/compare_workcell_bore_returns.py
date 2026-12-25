"""Compare registered mid-bore clearances in a supplied workcell GLB."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import PINS, ROOT, bore_radius

REFERENCE = ROOT / "complex-workcell-bore-resolution-source-v1.json"
REFERENCE_SHA = "760b3cbffa75e08fbba69ad53deda6eec0ebbd0d9ba9cb60476a2b4892da28c6"
SOURCE_NAME = "complex-workcell-002.glb"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def compare(candidate, tolerance_um):
    if not np.isfinite(tolerance_um) or tolerance_um < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    raw = REFERENCE.read_bytes()
    if digest(raw) != REFERENCE_SHA or digest((ROOT / SOURCE_NAME).read_bytes()) != PINS[SOURCE_NAME]:
        raise ValueError("Changed source reference")
    ref, = [r for r in json.loads(raw)["cases"] if r["file"] == SOURCE_NAME]
    source = trimesh.load_scene(ROOT / SOURCE_NAME, process=False)
    scene = trimesh.load_scene(io.BytesIO(candidate), file_type="glb", process=False)
    nodes = set(scene.graph.nodes_geometry)
    rows = []
    for record in ref["bushings"]:
        name = record["name"]
        transform, geom = source.graph[name]
        if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
            raise ValueError("Unexpected source transform")
        y = float(source.geometry[geom].bounds.mean(axis=0)[1])
        center = np.array(record["center_xz_m"])
        row = dict(name=name, section_y_m=y, center_xz_m=center.tolist(),
                   source_clearance_um=record["radial_clearance_um"], candidate_clearance_um=None,
                   delta_um=None, status="missing_node")
        if name in nodes:
            transform, geom = scene.graph[name]
            mesh = scene.geometry[geom].copy()
            mesh.apply_transform(transform)
            segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
            try:
                if segments is None or not len(segments):
                    raise ValueError("No source-plane intersection")
                radius = bore_radius(segments, center)
            except ValueError:
                row["status"] = "unresolved_section"
            else:
                clearance = (radius - .00998) * 1e6
                delta = clearance - row["source_clearance_um"]
                row.update(candidate_clearance_um=clearance, delta_um=delta,
                           status="within_screen" if abs(delta) <= tolerance_um else "outside_screen")
        rows.append(row)
    return dict(schema="daedalus.workcell_bore_return.v1", source_sha256=PINS[SOURCE_NAME],
                candidate_sha256=digest(candidate), tolerance_um=tolerance_um, rows=rows,
                scope="Named local GLB nodes at source mid-plane and fixed source axis. "
                      "A missing or open profile is unresolved. No full-depth or service qualification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance-um", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.tolerance_um), indent=2, allow_nan=False))
