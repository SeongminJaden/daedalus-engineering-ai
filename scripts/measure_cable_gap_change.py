"""Separate changes in projected cable spacing and width at matched axial stations."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def profile_pair(meshes, x_m):
    intervals = {}
    for name in ("cable-1", "cable-2"):
        segments = trimesh.intersections.mesh_plane(meshes[name], [1, 0, 0], [x_m, 0, 0])
        if not len(segments):
            raise ValueError(f"No section for {name} at {x_m} m")
        z = segments[:, :, 2] * 1000
        intervals[name] = [float(z.min()), float(z.max())]
    high, low = np.array(list(intervals.values()))
    return dict(intervals_z_mm=intervals, gap_mm=high[0] - low[1],
                midpoint_spacing_mm=high.mean() - low.mean(),
                combined_half_width_mm=(np.ptp(high) + np.ptp(low)) / 2)


def compare(source, export):
    files = [source, export]
    meshes = [{m.metadata.get("name"): m for m in trimesh.load_scene(p, process=False).dump()}
              for p in files]
    rows = []
    for station in (575., 1140., 1145., 1149., 1149.5):
        a, b = [profile_pair(m, station / 1000) for m in meshes]
        spacing = b["midpoint_spacing_mm"] - a["midpoint_spacing_mm"]
        width = b["combined_half_width_mm"] - a["combined_half_width_mm"]
        rows.append(dict(x_mm=station, source=a, export=b, midpoint_spacing_change_mm=spacing,
                         half_width_change_mm=width, gap_change_mm=b["gap_mm"] - a["gap_mm"]))
    return dict(job=400, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                export_sha256=hashlib.sha256(export.read_bytes()).hexdigest(), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.export), indent=2, allow_nan=False))
