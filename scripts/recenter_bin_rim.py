"""Test a laterally translated square across the complete job 400 bin entry."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M
from scripts.measure_bin_rim_sweep import sweep


def feasible_box(segments, center, side=.22793, limit=.001):
    """Necessary XZ centre bounds from four actual surface points in one slice."""
    if not 0 < limit < side / 2:
        raise ValueError("Lateral search limit must lie inside the square half-width")
    c = np.asarray(center)
    endpoints = segments - c
    a, b = endpoints[:, 0], endpoints[:, 1]
    d = b - a
    bounds, witnesses = [], []
    for i in (0, 1):
        j = 1 - i
        mask = (d[:, j] != 0.) & (a[:, j] * b[:, j] <= 0.)
        t = -a[mask, j] / d[mask, j]
        hits = (a[mask] + t[:, None] * d[mask])[:, i]
        collinear = (a[:, j] == 0.) & (b[:, j] == 0.)
        hits = np.r_[hits, a[collinear, i], b[collinear, i]]
        left, right = hits[(hits < -limit)], hits[(hits > limit)]
        if not len(left) or not len(right):
            raise ValueError("Both sides must have a measured wall intersection")
        lo, hi = left.max(), right.min()
        # Each wall point remains inside the perpendicular span throughout
        # the search box. A collision-free square must lie between them.
        bounds.append([max(-limit, lo + side / 2), min(limit, hi - side / 2)])
        witnesses.append([float(lo + c[i]), float(hi + c[i])])
    return np.array(bounds), witnesses


def evaluate(mesh, center, floor=.790, section=.805, side=.22793):
    seg = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, section, 0])[:, :, [0, 2]]
    box, walls = feasible_box(seg, center, side)
    nominal = sweep(mesh.triangles, center, floor=floor, side=side)
    row = dict(center_xz_m=list(center), nominal_side_mm=nominal["square_contact_side_mm"],
               necessary_offset_xz_intervals_mm=(box * 1000).tolist(), section_wall_coords_m=walls)
    if np.any(box[:, 1] < box[:, 0] - 1e-10):
        return dict(row, outcome="excluded_in_search_box")
    trial = np.asarray(center) + box.mean(axis=1)
    checked = sweep(mesh.triangles, trial, floor=floor, side=side)
    margin_mm = (checked["square_contact_side_mm"] - side * 1000) / 2
    # For every centre in the search domain, a larger square must also
    # clear each opposing pair of section wall points.
    upper_mm = (min(hi - lo for lo, hi in walls) - side) * 500
    if margin_mm > upper_mm + 1e-7:
        raise ValueError("Measured clearance exceeds the paired wall bound")
    return dict(row, upper_linf_clearance_mm=upper_mm, outcome="admitted" if margin_mm > 1e-7 and
                checked["first_contact_for_test_side"] is None else "unresolved",
                offset_xz_mm=((trial - center) * 1000).tolist(), checked=checked,
                minimum_linf_clearance_mm=margin_mm)


def inspect(path):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                bins=[evaluate(mesh, c) for c in CENTRES_M])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, side_mm=227.930, yaw_degrees=0, search_half_width_mm=1.,
                          section_y_m=.805, floor_y_m=.790,
                          source=inspect(args.source), export=inspect(args.export)), indent=2))
