"""Bound the shortest planar shift between jaw and source-pin commands."""
import json

import numpy as np
from scipy.optimize import linprog, minimize

from scripts.workcell_jaw_pin import ANGLES, AXES, CENTRES_M, approach, load, planes, read

PARENT = "b3eb1e842c47811b0f5b99ec60cc12b379f457b77e958f6449ebc439cfc9a070"


def closest(jaw, pin, start):
    """Verify a candidate distance by separately supporting both polygons."""
    a, b = jaw
    c, d = pin

    def gradient(x):
        diff = x[:2]-x[2:]
        return np.r_[diff, -diff]

    result = minimize(lambda x: .5*np.sum((x[:2]-x[2:])**2), start,
                      jac=gradient, method="SLSQP", options={"ftol": 1e-14},
                      constraints=[dict(type="ineq", fun=lambda x: b-a@x[:2]),
                                   dict(type="ineq", fun=lambda x: d-c@x[2:])])
    j, p = result.x[:2], result.x[2:]
    if not result.success or np.max(a@j-b)>1e-10 or np.max(c@p-d)>1e-10:
        raise ValueError("Invalid command pair")
    upper = float(np.linalg.norm(j-p))
    if upper <= 1e-10:
        raise ValueError("Expected disjoint command sets")
    direction = (j-p)/upper

    def support(vector, region):
        fit = linprog(vector, A_ub=region[0], b_ub=region[1], bounds=(None, None),
                      options={"primal_feasibility_tolerance": 1e-10})
        if not fit.success:
            raise ValueError("Could not verify supporting line")
        return fit.fun

    lower = support(direction, jaw)+support(-direction, pin)
    if lower <= 0 or abs(upper-lower)>1e-8:
        raise ValueError("Distance bounds disagree")
    return j, p, lower, upper


def study():
    parent = json.loads(read("workcell-web-400-jaw-pin.json", PARENT))
    fits = json.loads(read("workcell-web-400-jaw-center.json", parent["parent_sha256"]))
    archive = json.loads(read("workcell-web-400-jaw-angles.json", fits["prior_sha256"]))
    scene = load(read("complex-workcell-001.glb", archive["source"]["sha256"]))
    rows = []
    for row in parent["rows"]:
        if row["jaws"] != "export" or row["shared_pass"] or row["free_mm"] > .1:
            continue
        name = row["name"]
        _, i, k = name.split("-")
        nominal = np.array(CENTRES_M[int(i)])*1000 + np.array([int(k)%3-1, 1-int(k)//3])*70
        mesh = scene.geometry[name]
        origin, normals, support = planes(mesh)
        offset = nominal-origin*1000
        room = support*1000-9.98-normals@offset
        target = np.array([archive["export"]["contacts"][name][f"{ang}deg_24mm"] for ang in ANGLES])
        jaw = np.vstack([AXES, -AXES]), .1+np.r_[target, -target]
        pin = normals, room-.001
        start = np.r_[fits["export"][name]["shift_xz_mm"], row["command_xz_mm"]]
        j, p, lower, upper = closest(jaw, pin, start)
        if np.linalg.norm(j) > .5 or approach(mesh, (offset+p)*.001) is not None:
            raise ValueError("Unverified contact window or pin sweep")
        rows.append(dict(name=name, jaw_xz_mm=j.tolist(), pin_xz_mm=p.tolist(),
                         midpoint_error_mm=float(max(abs(AXES@j-target))),
                         gap_um=float(min(room-normals@p)*1000),
                         lower_um=lower*1000-1e-6, upper_um=upper*1000+1e-6))
    return dict(schema="daedalus.jaw_separation.v1", parent_sha256=PARENT, rows=rows,
                scope="WEB 400 jaw-only passes that failed the common source-pin command. "
                      "Ideal planar offsets without positioning error. Numerical bounds padded by 1e-6 µm per side.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
