"""Measure projected cable-jacket gaps at 5 mm stations through the job 400 workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from core.section_clearance import measure

WINDOW = [.03, .11, .743, .775]
ORIGINAL_MM = (150, 575, 1000)


def sweep(mesh, stations_mm):
    # Discard faces whose axis-aligned bounds cannot meet the YZ window.
    # Face selection is independent of primitive names and connectivity.
    yz = mesh.triangles[:, :, [2, 1]]
    keep = np.all(yz.max(axis=1) >= WINDOW[::2], axis=1) & np.all(
        yz.min(axis=1) <= WINDOW[1::2], axis=1)
    subset = mesh.submesh([keep], append=True, repair=False)
    scene = trimesh.Scene(subset)
    rows = []
    for station in stations_mm:
        section = measure(scene, plane="x", at=station / 1000, project="z", window=WINDOW)
        rows.append(dict(x_mm=station, interval_count=section["interval_count"],
                         gaps_mm=[1000 * g for g in section["gaps_m"]]))
    return rows


def summary(rows):
    if any(row["interval_count"] != 8 for row in rows):
        raise ValueError("Expected eight separate projected intervals at every station")
    gaps = np.array([r["gaps_mm"] for r in rows])
    i, j = np.unravel_index(gaps.argmin(), gaps.shape)
    u, v = np.unravel_index(gaps.argmax(), gaps.shape)
    return dict(minimum_gap_mm=float(gaps[i, j]), minimum_x_mm=rows[i]["x_mm"],
                minimum_gap_rank=int(j + 1), maximum_gap_mm=float(gaps[u, v]),
                maximum_x_mm=rows[u]["x_mm"], maximum_gap_rank=int(v + 1))


def compare(directory):
    stations = list(range(5, 1150, 5))
    result = dict(job=400, window_zz_yy_m=WINDOW,
                  projected_axis="Z", station_axis="X", station_spacing_mm=5)
    for key, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        mesh = trimesh.load_scene(path, process=False).to_mesh()
        rows = sweep(mesh, stations)
        # Resolve the sampled minimum near the terminal from within both ends.
        near_ends = [i / 2 for i in (*range(1, 20), *range(2281, 2300))]
        end_rows = sweep(mesh, near_ends)
        result[key] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           three_stations=summary([r for r in rows if r["x_mm"] in ORIGINAL_MM]),
                           full_sweep=summary(rows), rows=rows, end_sweep=summary(end_rows),
                           end_rows=end_rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2, allow_nan=False))
