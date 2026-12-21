"""Bracket continuous and discrete heading limits for four archived job 400 sites."""
import json
import math

import numpy as np

from scripts.workcell_heading_recovery import approach, margin, recover, rotate, travel, worst_angle

PARENT = "ea2d4049680eef811847eb3e3330771d959ce193c663babae4decf6f35d8f98e"


def interval(offset, normals, support, bound):
    """Intersect per-facet linear constraints on inward travel, in micrometres."""
    distance = np.linalg.norm(offset)
    if distance == 0 or not 0 <= bound <= math.pi:
        raise ValueError("Undefined direction or arc")
    unit = -offset / distance
    alignment = np.clip(normals @ unit, -1, 1)
    slope = np.cos(np.maximum(0, np.arccos(alignment)-bound))
    room = (support - travel.RADIUS - normals @ offset) * 1e6 - travel.ERROR_UM
    if np.any((slope == 0) & (room <= 0)):
        return None
    lower = max(0., float(np.max(room[slope < 0]/slope[slope < 0], initial=-np.inf)))
    upper = min(distance*1e6, float(np.min(room[slope > 0]/slope[slope > 0], initial=np.inf)))
    return (lower, upper) if lower < upper else None


def bracket(mesh, offset, normals, support):
    def witness(deg):
        bound = math.radians(deg)
        step, slack, _ = recover(offset, normals, support, bound)
        motion = step * travel.STEP_UM * 1e-6
        angle = worst_angle(offset, motion, normals, support, bound)
        point = offset + motion*rotate(-offset/np.linalg.norm(offset), angle)
        limit, normal = margin(point, normals, support, travel.RADIUS)
        contact = approach(mesh, point + normal*travel.ERROR_UM*1e-6)
        if abs(limit-travel.ERROR_UM-slack) > 1e-8 or (contact is None) != (slack > 0):
            raise ValueError("Triangle witness disagrees with facet prediction")
        return dict(bound_deg=deg, worst_deg=math.degrees(angle), command_um=step*travel.STEP_UM,
                    slack_um=slack, interval_um=interval(offset,normals,support,bound),
                    normal_xz=normal.tolist(), contact_mm=contact)

    lo, hi = 0, 5000
    while hi-lo > 1:
        mid = (lo+hi)//2
        if recover(offset,normals,support,math.radians(mid/1000))[1] > 0:
            lo = mid
        else:
            hi = mid
    passed, failed = witness(lo/1000), witness(hi/1000)
    if passed["slack_um"] <= 0 or failed["slack_um"] > 0:
        raise ValueError("Missing discrete transition")
    if failed["interval_um"] is not None:
        raise ValueError("Grid failure alone cannot certify continuous infeasibility")
    return dict(clear=passed, grid_failure=failed, continuous_failure_deg=failed["bound_deg"])



def study():
    parent = json.loads(travel.read("workcell-heading-recovery-400.json", PARENT))
    archive = json.loads(travel.read("workcell-bore-contacts-v1.json", travel.CONTACT_SHA256))
    axes = {c["name"]: np.asarray(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    mesh = next(iter(travel.load(travel.read("workcell-bushing-collision-v1.glb", archive["collision_sha256"])).geometry.values()))
    _, normals, support = travel.planes(mesh)
    sites = [r["name"] for r in parent["rows"] if r["status"] == "infeasible"]
    return dict(schema="daedalus.workcell_heading_limit.v1", parent_sha256=PARENT,
                step_um=travel.STEP_UM, error_um=travel.ERROR_UM,
                scope="Offline job 400 offsets. Symmetric heading uncertainty. No centre crossing.",
                sites={name:bracket(mesh,axes[name],normals,support) for name in sites})


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
