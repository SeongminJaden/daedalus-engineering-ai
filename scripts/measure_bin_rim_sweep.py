"""Continuous vertical passage of a centred square through the job 400 bin rims."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M


def clip(poly, axis, bound, sign):
    """Clip a convex 3D polygon against one inclusive axis-aligned halfspace."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        da, db = sign * (a[axis] - bound), sign * (b[axis] - bound)
        if da >= 0:
            out.append(a)
        if da * db < 0:
            crossing = a + (b - a) * (da / (da - db))
            crossing[axis] = bound
            out.append(crossing)
    return np.asarray(out).reshape(-1, 3)


def sweep(triangles, center, *, floor=.790, side=.22793):
    c = np.asarray(center)
    if side <= 0 or side >= .25:
        raise ValueError("Expected a positive test side below the search window width")
    # A width below 250 mm can contact only triangles overlapping this window.
    proj = triangles[:, :, [0, 2]] - c
    use = ((triangles[:, :, 1].max(axis=1) >= floor) &
           (proj.min(axis=1) <= .125).all(axis=1) & (proj.max(axis=1) >= -.125).all(axis=1))
    best, contact = None, None
    for index in np.flatnonzero(use):
        tri = triangles[index]
        poly = clip(tri, 1, floor, 1)
        if not len(poly):
            continue
        a = poly[:, [0, 2]] - c
        d = np.roll(a, -1, axis=0) - a
        edges = np.roll(poly, -1, axis=0) - poly
        points = [poly]
        for direction in ([1, 1], [1, -1], [1, 0], [0, 1]):
            den = d @ direction
            t = np.divide(-(a @ direction), den, out=np.zeros_like(den), where=den != 0.).clip(0, 1)
            points.append(poly + t[:, None] * edges)
        # A projected face covering the centre can have an interior minimum.
        # Intersect the 3D clipped polygon with the vertical centre line.
        # Halfspace clipping also covers edge-on triangles after a yaw.
        on_axis = poly
        for axis, mid in ((0, c[0]), (2, c[1])):
            on_axis = clip(clip(on_axis, axis, mid, 1), axis, mid, -1)
        if len(on_axis):
            points.append(on_axis)
        candidates = np.concatenate(points)
        widths = np.max(abs(candidates[:, [0, 2]] - c), axis=1)
        j = np.argmin(widths)
        if best is None or widths[j] < best[0]:
            best = (widths[j], int(index), candidates[j].tolist())
        # Highest intersection with the specified swept prism is the first
        # height where a horizontal leading face touches on descent.
        for axis, mid in ((0, c[0]), (2, c[1])):
            poly = clip(poly, axis, mid - side / 2, 1)
            poly = clip(poly, axis, mid + side / 2, -1)
        if len(poly):
            point = poly[np.argmax(poly[:, 1])]
            if contact is None or point[1] > contact["xyz_m"][1]:
                contact = dict(face=int(index), xyz_m=point.tolist())
    if best is None or best[0] >= .125:
        raise ValueError("Contact width unresolved inside the 250 mm search window")
    return dict(square_contact_side_mm=float(best[0] * 2000), face=best[1],
                limiting_xyz_m=best[2], first_contact_for_test_side=contact)


def inspect(path, centers=CENTRES_M, side=.22793):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                mesh_top_y_m=float(mesh.bounds[1, 1]),
                bins=[sweep(mesh.triangles, c, side=side) for c in centers])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--offset-um", type=float, nargs=2, default=(0., 0.), metavar=("X", "Z"),
                        help="Common lateral datum correction for all four bin centres")
    parser.add_argument("--side-mm", type=float, default=227.930, help="Side of the square swept along Y")
    args = parser.parse_args()
    if not np.all(np.isfinite(args.offset_um)) or not 0 < args.side_mm < 250:
        parser.error("Expected a finite offset and a side strictly between 0 and 250 mm")
    centers = (np.asarray(CENTRES_M) + np.asarray(args.offset_um) / 1e6).tolist()
    side = args.side_mm / 1000
    print(json.dumps(dict(job=400, lower_y_m=.790, test_side_mm=args.side_mm,
                          centers_xz_m=centers, source=inspect(args.source, centers, side),
                          export=inspect(args.export, centers, side)), indent=2, allow_nan=False))
