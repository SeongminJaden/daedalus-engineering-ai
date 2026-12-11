"""Measure fixed-centre, axis-aligned vertical gripper envelopes in job 400 bin sections."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

HEIGHTS_M = (.790, .805, .820)
CENTRES_M = ((.06, -.62), (.33, -.62), (.60, -.62), (.87, -.62))


def section_access(segments, center):
    """XZ centre-line widths and distance to first contact for a growing square."""
    a = segments[:, 0] - center
    b = segments[:, 1] - center
    # Drop only segments whose box lies outside the source bin neighbourhood.
    keep = np.all(np.minimum(a, b) <= .125, axis=1) & np.all(np.maximum(a, b) >= -.125, axis=1)
    a, b = a[keep], b[keep]
    if not len(a):
        raise ValueError("No surfaces in the bin window")
    d = b - a
    widths = []
    for axis in (0, 1):
        perpendicular = 1 - axis
        crossing = (d[:, perpendicular] != 0.) & (a[:, perpendicular] * b[:, perpendicular] <= 0)
        along = (a[crossing, axis] - a[crossing, perpendicular] *
                 d[crossing, axis] / d[crossing, perpendicular])
        on_line = (a[:, perpendicular] == 0.) & (b[:, perpendicular] == 0.)
        if np.any(on_line):
            along = np.r_[along, a[on_line, axis], b[on_line, axis]]
        lower, upper = along[(along < 0) & (along >= -.125)], along[(along > 0) & (along <= .125)]
        widths.append(float((upper.min() - lower.max()) * 1000) if len(upper) and len(lower) else None)

    # The piecewise-linear L-infinity distance along each segment reaches
    # a minimum at an endpoint or a crossing of |x| = |z|. Include axis
    # roots for segments which lie entirely on a diagonal through the centre.
    distances = []
    for signs in ((1., 1.), (1., -1.), (1., 0.), (0., 1.)):
        den = d @ signs
        t = np.divide(-(a @ signs), den, out=np.zeros_like(den), where=den != 0).clip(0, 1)
        distances.append(a + t[:, None] * d)
    points = np.concatenate([a, b, *distances])
    half_widths = np.max(abs(points), axis=1)
    i = int(np.argmin(half_widths))
    if half_widths[i] >= .125:
        raise ValueError("Increase the bin window to resolve the first contact")
    return dict(centerline_widths_xz_mm=widths, square_contact_side_mm=float(2000 * half_widths[i]),
                contact_xz_m=(points[i] + center).tolist())


def inspect(path):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    rows = []
    for y in HEIGHTS_M:
        cut = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])[:, :, [0, 2]]
        rows.append([section_access(cut, c) for c in CENTRES_M])
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), rows_by_height_then_bin=rows,
                min_square_contact_side_mm_by_bin=[min(row[i]["square_contact_side_mm"]
                                                       for row in rows) for i in range(len(CENTRES_M))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, planes_y_m=HEIGHTS_M, centres_xz_m=CENTRES_M,
                          source=inspect(args.source), export=inspect(args.export)), indent=2))
