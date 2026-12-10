"""Measure projected blade intervals at a fixed y section in workcell coordinates."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import trimesh


def section(blob, section_y):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, section_y, 0])
    spans = sorted((min(line[:, 0]), max(line[:, 0]), max(line[:, 2])) for line in segments)
    intervals = []
    tops = []
    for left, right, top in spans:
        if intervals and left <= intervals[-1][1] + 1e-8:
            intervals[-1][1] = max(intervals[-1][1], right)
            tops[-1] = max(tops[-1], top)
        else:
            intervals.append([left, right])
            tops.append(top)
    return dict(sha256=hashlib.sha256(blob).hexdigest(), section_y_m=section_y,
                blade_count=len(intervals), projected_intervals_m=intervals, top_z_m=tops,
                widths_m=[right - left for left, right in intervals])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--section-y", type=float, default=0.)
    args = parser.parse_args()
    print(json.dumps(section(args.input.read_bytes(), args.section_y), indent=2))
