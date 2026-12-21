"""Find a common diagnostic pin on the four archived sites with residual interference."""
import json
import math

import numpy as np

from scripts.workcell_heading_recovery import approach, margin, recover, rotate, travel, worst_angle

PARENT = "9f1a313db48f15bf51276d5420218c13ac99b2b2f0037158b48cc4dc1bfbc8d3"
CAP_UM = 19960
BOUND = math.radians(5)


def largest_gauge(slack_um):
    """Tangency is contact. The integer diameter must be strictly below the boundary."""
    return min(CAP_UM, math.ceil(CAP_UM + 2*slack_um) - 1)


def study():
    parent = json.loads(travel.read("workcell-heading-limit-400.json", PARENT))
    archive = json.loads(travel.read("workcell-bore-contacts-v1.json", travel.CONTACT_SHA256))
    axes = {c["name"]: np.asarray(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    mesh = next(iter(travel.load(travel.read("workcell-bushing-collision-v1.glb", archive["collision_sha256"])).geometry.values()))
    _, normals, support = travel.planes(mesh)
    if not math.isclose(travel.RADIUS*2e6, CAP_UM):
        raise ValueError("Changed baseline pin")
    optima = {name: recover(axes[name], normals, support, BOUND) for name in parent["sites"]}
    common = min(largest_gauge(s) for _, s, _ in optima.values())
    rows = []
    for name, (step, slack, upper) in optima.items():
        offset = axes[name]
        motion = step * travel.STEP_UM * 1e-6
        theta = worst_angle(offset, motion, normals, support, BOUND)
        point = offset + motion * rotate(-offset/np.linalg.norm(offset), theta)
        checks = []
        for diameter in (common, common+1, CAP_UM):
            limit, normal = margin(point, normals, support, diameter * .5e-6)
            remaining = limit - travel.ERROR_UM
            hit = approach(mesh, point + normal*travel.ERROR_UM*1e-6, radius_mm=diameter/2000)
            if (abs(remaining - slack - (CAP_UM-diameter)/2) > 1e-8 or
                    (hit is None) != (remaining > 0)):
                raise ValueError("Radius shift and insertion witness disagree")
            checks.append(dict(diameter_um=diameter, slack_um=remaining, first_contact_mm=hit,
                               continuous_upper_um=upper+(CAP_UM-diameter)/2))
        rows.append(dict(name=name, motion_um=step*travel.STEP_UM, worst_deg=math.degrees(theta),
                         individual_um=largest_gauge(slack), checks=checks))
    if any(r["checks"][0]["first_contact_mm"] for r in rows) or not any(
            r["checks"][1]["continuous_upper_um"] <= 0 for r in rows):
        raise ValueError("Common gauge transition unverified")
    return dict(schema="daedalus.workcell_heading_gauge.v1", parent_sha256=PARENT,
                common_diameter_um=common, diameter_step_um=1, heading_bound_deg=5,
                error_um=travel.ERROR_UM, rows=rows,
                scope="Offline job 400 diagnostic gauge only. Individual radial commands. Vertical pin.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
