"""Extract the five source meshes around job 400 roller 12 and score its pin sections."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

SOURCE_SHA256 = "7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b"
NAMES = ("rail-0", "rail-1", "roller-12", "pin-12-0", "pin-12-1")
AXIS_XY_M = np.array([.6, .78])
STATIONS_Z_M = (.001, .0025, .004, -.401, -.4025, -.404)


def sections(mesh):
    rows = []
    for z in STATIONS_Z_M:
        cut = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        contours = []
        for entity in cut.entities if cut is not None else ():
            points = cut.vertices[entity.points, :2]
            lo, hi = points.min(axis=0), points.max(axis=0)
            if np.any(lo > AXIS_XY_M + [.025, .035]) or np.any(hi < AXIS_XY_M - [.025, .035]):
                continue
            contours.append(dict(closed=bool(np.array_equal(points[0], points[-1])),
                                 center_xy_m=((lo + hi) / 2).tolist(),
                                 size_xy_mm=((hi - lo) * 1000).tolist()))
        rows.append(dict(z_m=z, contours=contours))
    return rows


def extract(source, output):
    blob = source.read_bytes()
    if hashlib.sha256(blob).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the original WEB job 400 source GLB")
    original = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    scene = trimesh.Scene()
    for name in NAMES:
        transform, geometry = original.graph[name]
        scene.add_geometry(original.geometry[geometry], transform=transform, node_name=name, geom_name=name)
    isolated = scene.export(file_type="glb")
    loaded = trimesh.load_scene(io.BytesIO(isolated), file_type="glb", process=False)
    for name in NAMES:
        t0, g0 = original.graph[name]
        t1, g1 = loaded.graph[name]
        a, b = original.geometry[g0], loaded.geometry[g1]
        if not all(np.array_equal(x, y) for x, y in (
                (t0, t1), (a.vertices, b.vertices), (a.faces, b.faces),
                (a.visual.vertex_colors, b.visual.vertex_colors))):
            raise ValueError(f"Export changed {name}")
    reference = sections(original.to_mesh())
    if sections(loaded.to_mesh()) != reference:
        raise ValueError("Source and isolated pin sections differ")
    output.mkdir(parents=True, exist_ok=True)
    file = output / "roller-12.glb"
    file.write_bytes(isolated)
    record = dict(case="roller-pin-isolation-001", source_job=400, source_sha256=SOURCE_SHA256,
                  file=file.name, sha256=hashlib.sha256(isolated).hexdigest(), bytes=len(isolated),
                  nodes=list(NAMES), bounds_xyz_m=loaded.bounds.tolist(),
                  triangles=sum(len(m.faces) for m in loaded.geometry.values()),
                  axis_xy_m=AXIS_XY_M.tolist(), sections=reference)
    (output / "manifest.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    build = commands.add_parser("extract")
    build.add_argument("source", type=Path)
    build.add_argument("output", type=Path)
    score = commands.add_parser("measure")
    score.add_argument("mesh", type=Path)
    args = parser.parse_args()
    if args.action == "extract":
        result = extract(args.source, args.output)
    else:
        data = args.mesh.read_bytes()
        scene = trimesh.load_scene(io.BytesIO(data), file_type="glb", process=False)
        result = dict(sha256=hashlib.sha256(data).hexdigest(), sections=sections(scene.to_mesh()))
    print(json.dumps(result, indent=2, allow_nan=False))
