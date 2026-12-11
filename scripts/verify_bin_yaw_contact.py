"""Independently replay archived workcell yaw contacts using triangle barycentric coordinates."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M


def highest_contact(triangles, center_m, side_mm, yaw_deg, floor_mm):
    angle = np.deg2rad(yaw_deg)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    local = (triangles[:, :, [0, 2]] - center_m * 1000) @ rotation
    half = side_mm / 2
    candidate = ((local.min(axis=1) <= half).all(axis=1) & (local.max(axis=1) >= -half).all(axis=1)
                 & (triangles[:, :, 1].max(axis=1) >= floor_mm))
    highest = None
    for i in np.flatnonzero(candidate):
        x, z = local[i].T
        y = triangles[i, :, 1] - floor_mm
        # A point belongs to the triangle iff its nonnegative weights sum to one.
        trial = linprog(-y, A_ub=[x, -x, z, -z, -y], b_ub=[half]*4+[0],
                        A_eq=[[1, 1, 1]], b_eq=[1], bounds=(0, 1), method="highs")
        if trial.status == 2:
            continue
        if not trial.success:
            raise ValueError(trial.message)
        height = floor_mm - trial.fun
        highest = height if highest is None else max(highest, height)
    return highest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--all-poses", action="store_true", help="Replay both archived yaw limits at every bin and signed error extreme")
    args = parser.parse_args()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-calibrated-yaw.json"
    cases = json.loads(archive.read_text())
    for name, path in (("source", args.source), ("export", args.export)):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        triangles = trimesh.load_scene(path, process=False).to_mesh().triangles * 1000
        replay = cases if args.all_poses else [max(cases, key=lambda c: c["yaw_limit_deg"])]
        for case in replay:
            if digest != case[name]["sha256"]:
                raise ValueError(f"Unexpected {name} geometry")
            floor = case["lowest_y_m"] * 1000
            relevant = triangles[triangles[:, :, 1].max(axis=1) >= floor]
            error = case["offset_limit_per_axis_mm"]
            yaw = case["yaw_limit_deg"]
            checks = contacts = 0
            for i, row in enumerate(case[name]["trays"]):
                expected = {(w["yaw_deg"], *w["offset_xz_mm"]): w["first_contact_y_m"] * 1000
                            for w in row["colliding_extreme_poses"]}
                if args.all_poses:
                    poses = product((-yaw, yaw), (-error, error), (-error, error))
                elif i == 0:
                    first = case["export"]["trays"][0]["colliding_extreme_poses"][0]
                    poses = [(first["yaw_deg"], *first["offset_xz_mm"])]
                else:
                    break
                datum = np.array(CENTRES_M[i]) + np.array(case["datum_xz_um"]) / 1e6
                for angle, x, z in poses:
                    center = datum + np.array([x, z]) / 1000
                    height = highest_contact(relevant, center, case["side_mm"], angle, floor)
                    target = expected.get((angle, x, z))
                    if ((height is None) != (target is None) or
                            (height is not None and abs(height - target) > 1e-5)):
                        raise ValueError(f"{name} bin {i} at {(angle, x, z)}: expected {target}, found {height}")
                    checks += 1
                    contacts += height is not None
                    if not args.all_poses:
                        print(name, "first_contact_y_mm", height)
            if args.all_poses:
                print(name, "yaw_limit_deg", yaw, "verified", checks, "contacts", contacts)
