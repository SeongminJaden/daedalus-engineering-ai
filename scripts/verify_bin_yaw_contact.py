"""Independently replay the first bin-0 yaw contact using triangle barycentric coordinates."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
import trimesh

from scripts.measure_bin_rim_access import CENTRES_M


def highest_contact(path, center_m, side_mm, yaw_deg, floor_mm):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles * 1000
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
    args = parser.parse_args()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-calibrated-yaw.json"
    cases = json.loads(archive.read_text())
    case = max(cases, key=lambda r: r["yaw_limit_deg"])
    witness = case["export"]["trays"][0]["colliding_extreme_poses"][0]
    center = (np.array(CENTRES_M[0]) + np.array(case["datum_xz_um"]) / 1e6 +
              np.array(witness["offset_xz_mm"]) / 1000)
    for name, path in (("source", args.source), ("export", args.export)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != case[name]["sha256"]:
            raise ValueError(f"Unexpected {name} geometry")
        height = highest_contact(path, center, case["side_mm"], witness["yaw_deg"], case["lowest_y_m"] * 1000)
        expected = witness["first_contact_y_m"] * 1000
        if name == "source" and height is not None:
            raise ValueError("Source has an unexpected contact")
        if name == "export" and (height is None or abs(height - expected) > 1e-5):
            raise ValueError("Export contact disagrees with the clipped-triangle witness")
        print(name, "first_contact_y_mm", height)
