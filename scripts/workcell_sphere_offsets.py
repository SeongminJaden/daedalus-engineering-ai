"""Resolve spherical probe controls at fixed registration offsets."""
import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.workcell_spherical_tip import RADIUS, archive, scene

PARENT = "c3cafe1eae093555e900b1005163c517d32bdfb57a6d64b9061d830d42f8e21a"


def check(tri, yz, depth=12):
    # Enclose the union of all X-shifted paths for clearance. Require a point
    # inside their common X interval to witness contact for every X shift.
    low, high = np.r_[24.5, yz], np.r_[1125.5, yz]
    floor = np.inf
    for level in range(depth+1):
        delta = np.maximum(tri.min(axis=1)-high, low-tri.max(axis=1))
        gaps = np.linalg.norm(np.maximum(delta, 0), axis=1)-RADIUS
        floor = min(floor, gaps[gaps > 0].min(initial=np.inf))
        tri = tri[gaps <= 0]
        if not len(tri):
            return dict(status="clear", depth=level, lower_mm=float(floor))
        points = tri.reshape(-1, 3)
        points = points[(points[:, 0] >= 25.5) & (points[:, 0] <= 1124.5)]
        if len(points):
            distance = np.linalg.norm(points[:, 1:]-yz, axis=1)
            i = distance.argmin()
            if distance[i] < RADIUS:
                return dict(status="contact", depth=level, point_mm=points[i].tolist(),
                            upper_mm=float(distance[i]-RADIUS))
        if level == depth or len(tri) > 100000:
            return dict(status="unresolved", depth=level)
        a, b, c = tri.transpose(1, 0, 2)
        ab, ac, bc = (a+b)/2, (a+c)/2, (b+c)/2
        tri = np.concatenate([np.stack(t, axis=1) for t in
                              ((a, ab, ac), (ab, b, bc), (ac, bc, c), (ab, bc, ac))])


def study(export):
    prior = archive("workcell-web-400-spherical-tip.json", PARENT)
    tilt = archive("workcell-web-400-cable-tilt.json", prior["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    original = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    tri = scene(export, original["sha256"]["export"])*1000
    if prior["xyz_error_mm"] != [.5, .05, 1.] or prior["radius_mm"] != RADIUS:
        raise ValueError("Changed probe assumptions")
    rows = {}
    for i, previous in enumerate(prior["cases"]["export"]["-100"]):
        if previous["status"] != "unresolved":
            continue
        rows[str(i)] = [dict(dy_mm=y, dz_mm=z, **check(tri, [769.9+RADIUS+y, 103-9*i+z]))
                        for y,z in product((-.05, .05), (-1., 1.))]
    return dict(schema="daedalus.sphere_offsets.v1", parent_sha256=PARENT, rows=rows,
                scope="Job 400, nominal -100 µm. Constant XYZ offsets per sweep. Four YZ "
                "corners with all X offsets. No inference about intermediate YZ values.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
