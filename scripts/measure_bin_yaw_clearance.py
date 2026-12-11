"""First-contact side length for a vertical square at a fixed bin centre and tool yaw."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M
from scripts.measure_bin_rim_sweep import sweep


def contact_side(triangles, center, yaw_deg, floor_m=.790):
    # Transform the entire scene into the gripper axes about its fixed centre.
    angle = np.deg2rad(yaw_deg)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    local = triangles.copy()
    local[:, :, [0, 2]] = (triangles[:, :, [0, 2]] - center) @ rotation
    return sweep(local, [0., 0.], floor=floor_m)["square_contact_side_mm"]


def inspect(path):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
    rows = []
    for yaw in (-.1, 0., .1):
        sides = [contact_side(triangles, np.array(c), yaw) for c in CENTRES_M]
        rows.append(dict(yaw_deg=yaw, first_contact_side_mm=sides))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, lowest_y_m=.790, centres_xz_m=CENTRES_M,
                          source=inspect(args.source), export=inspect(args.export)), indent=2))
