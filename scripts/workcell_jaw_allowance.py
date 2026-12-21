"""Bracket admissible independent placement error at the four travel-limited sites."""
import json

import numpy as np

from scripts.workcell_jaw_resolution import AXES, BOUND, ERROR, TRAVEL, approach, closest, fixtures, read

PARENT = "1cc76f8aa941f2e1498c6c297f7e133a4c48f302c7e8e84d6bb687cf8e76e39d"


def bracket(evaluate):
    # Increasing the radius shrinks both command sets and increases worst travel.
    low, high = evaluate(0.), evaluate(float(ERROR))
    if low["upper_um"] > TRAVEL or high["lower_um"] <= TRAVEL:
        raise ValueError("Expected a crossing within the original error interval")
    while high["error_um"]-low["error_um"] > .001:
        trial = evaluate((low["error_um"]+high["error_um"])/2)
        if trial["upper_um"] <= TRAVEL:
            low = trial
        elif trial["lower_um"] > TRAVEL:
            high = trial
        else:
            raise ValueError("Distance bounds straddle travel limit")
    return dict(feasible=low, excluded=high)


def site(target, mesh, offset, normals, room, old):
    start = np.r_[old["continuous_jaw_um"], old["continuous_pin_um"]]/1000

    def evaluate(error):
        jaw = np.vstack([AXES, -AXES]), (100-error+np.r_[target, -target])/1000
        pin = normals, (room-1-error)/1000
        j, p, lower, upper = closest(jaw, pin, start)
        if np.linalg.norm(j)*1000 > BOUND or np.linalg.norm(p)*1000 > 20:
            raise ValueError("Outside command radii")
        return dict(error_um=error, jaw_um=(j*1000).tolist(), pin_um=(p*1000).tolist(),
                    lower_um=lower*1000+2*error-1e-6, upper_um=upper*1000+2*error+1e-6)

    result = bracket(evaluate)
    for witness in result.values():
        point = np.array(witness["pin_um"])
        direction = normals[np.argmin(room-normals@point)]
        if approach(mesh, (point+offset+direction*witness["error_um"])*1e-6) is not None:
            raise ValueError("Facet witness collides during insertion")
    return result


def study():
    prior = json.loads(read("workcell-web-400-jaw-resolution.json", PARENT))
    sites = {r["name"]:r for r in prior["rows"] if not r["continuous_pass"]}
    rows = [dict(name=name, **site(target, mesh, offset, normals, room, sites[name]))
            for name, key, target, mesh, offset, normals, room in fixtures()
            if key == "export" and name in sites]
    if len(rows) != len(sites):
        raise ValueError("Missing fixture")
    return dict(schema="daedalus.jaw_allowance.v1", parent_sha256=PARENT, rows=rows,
                scope="Continuous WEB jaw and source pin commands. Equal independent endpoint "
                      "error radii under 80 µm worst travel. Static numerical bounds only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
