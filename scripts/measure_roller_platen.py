"""Measure the clearance under a guided, level platen spanning three adjacent rollers."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_sweep import clip


def crown(triangles, x):
    # The side boundaries fall in the gaps between the source rollers.
    bounds = [(0, x - .025, 1), (0, x + .025, -1), (2, -.35, 1), (2, -.05, -1)]
    candidates = triangles[:, :, 1].max(axis=1) >= .79
    for axis, bound, sign in bounds:
        candidates &= (sign * (triangles[:, :, axis] - bound)).max(axis=1) >= 0
    highest = None
    for polygon in triangles[candidates]:
        for axis, bound, sign in bounds:
            polygon = clip(polygon, axis, bound, sign)
            if not len(polygon):
                break
        if len(polygon):
            height = polygon[:, 1].max()
            highest = height if highest is None else max(highest, height)
    if highest is None:
        raise ValueError(f"No roller crown at x={x}")
    return float(highest)


def measure(path):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
    heights = np.array([crown(triangles, i * .05) for i in range(24)])
    gaps = []
    for start in range(len(heights) - 2):
        crowns = heights[start:start + 3]
        gaps.append(((crowns.max() - crowns) * 1000).tolist())
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                crown_y_m=heights.tolist(), gaps_mm_by_first_roller=gaps)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, platen_x_length_mm=150, platen_z_range_mm=[-350, -50],
                          source=measure(args.source), export=measure(args.export)), indent=2))
