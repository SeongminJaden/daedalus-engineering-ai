"""Separate heading errors recoverable by site-specific travel from residual failures."""
import json
import math

import numpy as np

from scripts.workcell_command_heading import approach, margin, rotate, travel, worst_angle

PARENT = "7f031fed906807d8fe331c1cc0ac15c678c711a9710608e323e3b1206e03b503"


def peak_step(last, score):
    """Leftmost maximum of a concave score on integer steps."""
    lo, hi = 0, last
    while lo < hi:
        mid = (lo + hi) // 2
        if score(mid) < score(mid+1):
            lo = mid + 1
        else:
            hi = mid
    return lo


def recover(offset, normals, support, bound):
    distance = np.linalg.norm(offset)
    unit = -offset / distance
    step = travel.STEP_UM * 1e-6
    tangent = np.array([-unit[1], unit[0]])
    angles = np.clip(np.arctan2(normals @ tangent, normals @ unit), -bound, bound)
    slope = (normals @ unit)*np.cos(angles) + (normals @ tangent)*np.sin(angles)
    initial = support - travel.RADIUS - normals @ offset

    def score(n):
        return float(np.min(initial - n*step*slope)*1e6 - travel.ERROR_UM)

    last = math.floor(distance / step)
    best = peak_step(last, score)
    # Unit normals bound clearance variation by the distance to the nearest grid point.
    return best, score(best), score(best) + travel.STEP_UM


def study():
    parent = json.loads(travel.read("workcell-command-heading-400.json", PARENT))
    archive = json.loads(travel.read("workcell-bore-contacts-v1.json", travel.CONTACT_SHA256))
    axes = {c["name"]: np.asarray(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    mesh = next(iter(travel.load(travel.read("workcell-bushing-collision-v1.glb", archive["collision_sha256"])).geometry.values()))
    _, normals, support = travel.planes(mesh)
    rows = []
    for prior in parent["rows"]:
        if prior["slack_um"] > 0:
            continue
        offset = axes[prior["name"]]
        bound = math.radians(prior["bound_deg"])
        best, slack, upper = recover(offset, normals, support, bound)
        motion = best * travel.STEP_UM * 1e-6
        angle = worst_angle(offset, motion, normals, support, bound)
        point = offset + motion * rotate(-offset/np.linalg.norm(offset), angle)
        limit, normal = margin(point, normals, support, travel.RADIUS)
        contact = approach(mesh, point + normal*travel.ERROR_UM*1e-6)
        if (abs(limit-travel.ERROR_UM-slack) > 1e-8 or (contact is None) != (slack > 0)
                or slack < prior["slack_um"] - 1e-8):
            raise ValueError("Unexpected clearance or triangle result")
        status = "recovered" if slack > 0 else "infeasible" if upper <= 0 else "grid_failure"
        rows.append(dict(name=prior["name"], bound_deg=prior["bound_deg"], shared_um=prior["command_um"],
                         shared_slack_um=prior["slack_um"], best_um=best*travel.STEP_UM, slack_um=slack,
                         continuous_upper_um=upper, worst_deg=math.degrees(angle), normal_xz=normal.tolist(),
                         first_contact_mm=contact, status=status))
    return dict(schema="daedalus.workcell_heading_recovery.v1", parent_sha256=PARENT,
                step_um=travel.STEP_UM, error_um=travel.ERROR_UM, rows=rows,
                scope="Archived job 400 failures only. Site-specific inward magnitude limited by centre distance.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
