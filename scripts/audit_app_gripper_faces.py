"""Screen the orientation of sampled inward-facing gripper surfaces."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.app_gripper_aperture import PLANES, digest, fixture
from scripts.check_complex_workcell_motion_visibility import first_hit


def faces(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = []
    for name, side in (("jaw-left", -1), ("jaw-right", 1)):
        if name not in scene.graph.nodes_geometry:
            raise ValueError("Missing named jaw")
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy().apply_transform(transform)
        direction = np.array([side, 0., 0.])
        for y in PLANES:
            distance, index = first_hit(mesh.triangles, [0, y, 0], direction, with_index=True)
            facing = None if index is None else float(mesh.face_normals[index] @ -direction)
            rows.append(dict(jaw=name, y_m=y, distance_mm=None if index is None else 1000*distance,
                             inward_normal_cosine=facing))
    return rows


def compare(candidate, source=None):
    source = fixture() if source is None else source
    report = dict(schema="daedalus.app_gripper_faces.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), normal_tolerance=0.01,
                  scope="First named-jaw hits from the midplane at fixed y and z=0. "
                        "Winding and local normal direction only; no contact mechanics.")
    try:
        a, b = faces(source), faces(candidate)
        rows = []
        for ref, got in zip(a, b, strict=True):
            x, y = ref["inward_normal_cosine"], got["inward_normal_cosine"]
            status = ("unresolved" if x is None or y is None else
                      "within_screen" if abs(x-y) <= .01 else "outside_screen")
            rows.append(dict(jaw=ref["jaw"], y_m=ref["y_m"], source_cosine=x,
                             supplied_cosine=y, status=status))
        report.update(status="measured", rows=rows)
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def reversed_left(source):
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    _, geom = scene.graph["jaw-left"]
    scene.geometry[geom].invert()
    return scene.export(file_type="glb")


def controls():
    source = fixture()
    return dict(schema="daedalus.app_gripper_faces_controls.v1",
                identity=compare(source, source), reversed_left=compare(reversed_left(source), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
