"""Measure opposing tooth support along the synthetic gripper at z=0."""
import io
import json

import numpy as np
import trimesh

from scripts import audit_app_gripper_function as baseline


def shifted(source, dy_mm, tooth=2):
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    _, key = scene.graph["jaw-left"]
    mesh = scene.geometry[key]
    mask = np.abs(mesh.vertices[:, 1] - baseline.aperture.TEETH[tooth]) < .0041
    if mask.sum() != 8:
        raise ValueError("Expected one box tooth")
    mesh.vertices[mask, 1] += dy_mm / 1000
    return scene.export(file_type="glb")


def intervals(mesh, x):
    lines = trimesh.intersections.mesh_plane(mesh, [1, 0, 0], [x, 0, 0])
    crossings = []
    for a, b in lines:
        if (a[2] > 0) != (b[2] > 0):
            crossings.append(1000 * (a[1] - a[2] * (b[1] - a[1]) / (b[2] - a[2])))
    if len(crossings) % 2 or not mesh.is_watertight:
        raise ValueError("Expected closed tooth sections")
    return np.asarray(sorted(crossings)).reshape(-1, 2)


def jaw_sections(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    sides = []
    for jaw, x in (("jaw-left", -.020), ("jaw-right", .020)):
        transform, key = scene.graph[jaw]
        sides.append(intervals(scene.geometry[key].copy().apply_transform(transform), x))
    return sides


def overlap(blob):
    left, right = jaw_sections(blob)
    return [round(sum(max(0., min(b, d) - max(a, c)) for a, b in left), 5) for c, d in right]


def report():
    source = baseline.aperture.fixture()
    rows = []
    for label, blob in (("source", source), ("shifted", shifted(source, 3)),
                        ("absent", baseline.aperture.fixture(omit_left_tooth=2))):
        prior = baseline.compare(blob, source)
        rows.append(dict(case=label, sha256=prior["supplied_sha256"], screens=prior["screens"],
                         opposing_length_mm=overlap(blob)))
    return dict(schema="daedalus.gripper_tooth_overlap.v1", rows=rows,
                scope="Synthetic box teeth at x = ±20 mm and z = 0. Opposing length per right tooth. "
                      "No pressure, stability or optimizer measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
