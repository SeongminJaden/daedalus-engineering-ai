"""Projected area of the paired rail/bench contact surfaces in WEB job 400."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
import trimesh

from scripts.measure_rail_section_height import DATA


def horizontal_union(mesh, y, normal):
    faces = mesh.triangles
    coplanar = np.all(np.abs(faces[:, :, 1] - y) <= 1e-8, axis=1)
    patches = faces[coplanar & (normal * mesh.face_normals[:, 1] > .999999)]
    return unary_union([Polygon(f[:, [0, 2]] * 1000) for f in patches])


def inspect(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected workcell geometry")
    parts = trimesh.load_scene(path, process=False).dump()
    bench, = [m for m in parts if m.metadata["name"] == "bench"]
    y = bench.bounds[1, 1]
    bench_top = horizontal_union(bench, y, 1)
    rails = []
    for name in ("rail-0", "rail-1"):
        rail, = [m for m in parts if m.metadata["name"] == name]
        footprint = horizontal_union(rail, rail.bounds[1, 1], 1)
        if footprint.is_empty:
            raise ValueError("Rail top footprint is empty")
        bottom = horizontal_union(rail, y, -1).intersection(footprint)
        support = bench_top.intersection(footprint)
        shared = bottom.intersection(support)
        categories = dict(both=shared.area, rail_only=bottom.difference(support).area,
                          bench_only=support.difference(bottom).area,
                          neither=footprint.difference(bottom.union(support)).area)
        np.testing.assert_allclose(sum(categories.values()), footprint.area, rtol=0., atol=1e-6)
        rails.append(dict(name=name, footprint_mm2=footprint.area, area_mm2=categories,
                          paired_fraction=shared.area/footprint.area))
    return dict(sha256=expected, interface_y_mm=y*1000, rails=rails)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    directory = parser.parse_args().workcell
    hashes = json.loads((DATA / "workcell-web-400-rail-bench-contact.json").read_text())["sha256"]
    print(json.dumps({asset: inspect(directory / name, hashes[asset]) for asset, name in
                      (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}, indent=2))
