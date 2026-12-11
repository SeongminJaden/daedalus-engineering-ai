"""Check a 225 mm square against a bounded planar pose error on the four WEB 400 trays."""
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


def inspect(path):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
    # Below the sweep floor geometry cannot meet the descending tool.
    triangles = triangles[triangles[:, :, 1].max(axis=1) >= .790]
    angle = math.radians(YAW_DEG)
    enclosing_mm = 1000 * (SIDE_M * (math.cos(angle) + math.sin(angle)) + 2 * OFFSET_M)
    rows = []
    for center in np.array(CENTRES_M):
        limit_mm = sweep(triangles, center)["square_contact_side_mm"]
        contacts = []
        for sign in (-1, 1):
            theta = sign * angle
            rotation = np.array([[math.cos(theta), -math.sin(theta)],
                                 [math.sin(theta), math.cos(theta)]])
            local = triangles.copy()
            local[:, :, [0, 2]] = (triangles[:, :, [0, 2]] - center) @ rotation
            for offset in itertools.product((-OFFSET_M, OFFSET_M), repeat=2):
                result = sweep(local, np.array(offset) @ rotation, side=SIDE_M)
                contact = result["first_contact_for_test_side"]
                if contact is not None:
                    contacts.append(dict(offset_xz_mm=(np.array(offset) * 1000).tolist(),
                                         yaw_deg=sign * YAW_DEG, first_contact_y_m=contact["xyz_m"][1]))
        rows.append(dict(nominal_contact_side_mm=limit_mm,
                         all_poses_clear_by_enclosure=bool(enclosing_mm < limit_mm),
                         colliding_extreme_poses=contacts))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), enclosing_side_mm=enclosing_mm,
                tested_extreme_poses_per_tray=8, trays=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, side_mm=1000*SIDE_M, offset_limit_per_axis_mm=1000*OFFSET_M,
                          yaw_limit_deg=YAW_DEG, lowest_y_m=.790,
                          source=inspect(args.source), export=inspect(args.export)), indent=2))
