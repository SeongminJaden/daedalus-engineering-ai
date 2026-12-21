"""Fit one XZ command to four jaw midpoints and a source pin constraint."""
import json

import numpy as np
from scipy.optimize import linprog

from scripts.workcell_diagonal_correction import approach, load, planes, read
from scripts.workcell_jaw_center import ANGLES, AXES, CENTRES_M

PARENT = "666f13cb3e3746fab1e837cf2dac3abe943ce27db944d50270922f6642c729d1"


def solve(midpoints, normals, room):
    """Minimize the maximum jaw error in mm with at least 1 µm pin clearance."""
    jaw = np.column_stack([np.vstack((AXES, -AXES)), -np.ones(8)])
    bore = np.column_stack([normals, np.zeros(len(room))])
    result = linprog([0, 0, 1], A_ub=np.vstack([jaw, bore]),
                     b_ub=np.r_[midpoints, -midpoints, room-.001], bounds=(None, None),
                     options={"primal_feasibility_tolerance": 1e-10})
    if not result.success:
        raise ValueError("No certified command")
    shift = result.x[:2]
    gap = float(np.min(room-normals@shift))
    peak = float(np.max(abs(midpoints-AXES@shift)))
    if gap < .001-1e-9 or np.linalg.norm(shift) > .5 or abs(peak-result.fun) > 1e-8:
        raise ValueError("Command exceeds the verified envelope")
    return shift, gap, peak


def study():
    fits = json.loads(read("workcell-web-400-jaw-center.json", PARENT))
    archive = json.loads(read("workcell-web-400-jaw-angles.json", fits["prior_sha256"]))
    scene = load(read("complex-workcell-001.glb", archive["source"]["sha256"]))
    rows = []
    for name in sorted(fits["source"]):
        _, i, j = name.split("-")
        nominal = np.array(CENTRES_M[int(i)])*1000 + np.array([int(j)%3-1, 1-int(j)//3])*70
        mesh = scene.geometry[name]
        origin, normals, support = planes(mesh)
        offset = nominal-origin*1000
        room = support*1000-9.98-normals@offset
        for key in ("source", "export"):
            contacts = archive[key]["contacts"][name]
            target = np.array([contacts[f"{a}deg_24mm"] for a in ANGLES])
            shift, gap, peak = solve(target, normals, room)
            free = fits[key][name]["peak_mm"]
            if peak < free-1e-7 or approach(mesh, (shift+offset)*.001) is not None:
                raise ValueError("Unexpected fit or obstructed insertion")
            rows.append(dict(name=name, jaws=key, free_mm=free, shared_mm=round(peak, 8),
                             command_xz_mm=shift.round(10).tolist(), pin_gap_um=round(gap*1000, 6),
                             shared_pass=peak <= .1))
    return dict(schema="daedalus.jaw_pin.v1", parent_sha256=PARENT, rows=rows,
                scope="Four 24 mm jaw strips, 0.1 mm midpoint allowance. One translation per part "
                      "also serves a 19.960 mm source pin with at least 1 µm nominal gap. "
                      "Sequential static checks, no compliance or simultaneous tool motion.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
