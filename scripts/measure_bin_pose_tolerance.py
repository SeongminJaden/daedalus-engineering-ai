"""Check a square against a bounded planar pose error on the four WEB 400 trays."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M
from scripts.measure_bin_rim_sweep import sweep

SIDE_M = .225
OFFSET_M = .0005
YAW_DEG = .5


def inspect(path, side_m=SIDE_M, offset_m=OFFSET_M, yaw_deg=YAW_DEG, datum_m=(0., 0.)):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
    # Below the sweep floor geometry cannot meet the descending tool.
    triangles = triangles[triangles[:, :, 1].max(axis=1) >= .790]
    angle = math.radians(yaw_deg)
    enclosing_mm = 1000 * (side_m * (math.cos(angle) + math.sin(angle)) + 2 * offset_m)
    yaws = sorted({-yaw_deg, yaw_deg})
    offsets = list(itertools.product(sorted({-offset_m, offset_m}), repeat=2))
    rows = []
    for center in np.array(CENTRES_M) + datum_m:
        limit_mm = sweep(triangles, center)["square_contact_side_mm"]
        contacts = []
        for yaw in yaws:
            theta = math.radians(yaw)
            rotation = np.array([[math.cos(theta), -math.sin(theta)],
                                 [math.sin(theta), math.cos(theta)]])
            local = triangles.copy()
            local[:, :, [0, 2]] = (triangles[:, :, [0, 2]] - center) @ rotation
            for offset in offsets:
                result = sweep(local, np.array(offset) @ rotation, side=side_m)
                contact = result["first_contact_for_test_side"]
                if contact is not None:
                    contacts.append(dict(offset_xz_mm=(np.array(offset) * 1000).tolist(),
                                         yaw_deg=yaw, first_contact_y_m=contact["xyz_m"][1]))
        rows.append(dict(nominal_contact_side_mm=limit_mm,
                         all_poses_clear_by_enclosure=bool(enclosing_mm < limit_mm),
                         colliding_extreme_poses=contacts))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), enclosing_side_mm=enclosing_mm,
                tested_extreme_poses_per_tray=len(yaws) * len(offsets), trays=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--side-mm", type=float, default=SIDE_M * 1000)
    parser.add_argument("--error-um", type=float, default=OFFSET_M * 1e6)
    parser.add_argument("--yaw-deg", type=float, default=YAW_DEG)
    parser.add_argument("--datum-um", type=float, nargs=2, metavar=("X", "Z"), default=(0., 0.))
    args = parser.parse_args()
    if (not 0 < args.side_mm < 250 or not 0 <= args.yaw_deg <= 45 or
            not 0 <= args.error_um < math.inf or not all(map(math.isfinite, args.datum_um))):
        parser.error("Expected a side in (0, 250) mm, yaw from 0 to 45 degrees and finite offsets with nonnegative error")
    params = dict(side_m=args.side_mm / 1000, offset_m=args.error_um / 1e6,
                  yaw_deg=args.yaw_deg, datum_m=np.array(args.datum_um) / 1e6)
    report = dict(job=400, side_mm=args.side_mm, offset_limit_per_axis_mm=args.error_um / 1000,
                  yaw_limit_deg=args.yaw_deg, lowest_y_m=.790,
                  source=inspect(args.source, **params), export=inspect(args.export, **params))
    if any(args.datum_um):
        report["datum_xz_um"] = args.datum_um
    print(json.dumps(report, indent=2))
