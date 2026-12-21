"""Evaluate reduced jaw orientation requirements on the three failed WEB 400 parts."""
from itertools import combinations
import json

import numpy as np

from scripts.workcell_jaw_grid import ANGLES, AXES, JAWS, PINS, TRAVEL, approach, fixtures, read

PARENT = "16b7c3c3e14b0cad856258679105269d5f7df4ba2f262af165f9f3a55f849908"
ERROR = 5


def candidates(target, gaps):
    residuals = target-JAWS@AXES.T
    pins = PINS[gaps >= 1+ERROR]
    if not len(pins):
        raise ValueError("No feasible pin")
    distances = ((JAWS[:, None]-pins)**2).sum(axis=2)
    nearest = distances.argmin(axis=1)
    travel = np.sqrt(distances.min(axis=1))+2*ERROR
    valid = np.flatnonzero(travel <= TRAVEL)
    if not len(valid):
        raise ValueError("No reachable jaw position")
    rows = []
    for size in range(1, 5):
        for subset in combinations(range(4), size):
            peak = abs(residuals[:, subset]).max(axis=1)+ERROR
            # Optimize the requested directions only, then prefer shorter moves.
            best = valid[np.lexsort((travel[valid], peak[valid]))[0]]
            rows.append(dict(angles_deg=[ANGLES[i] for i in subset],
                             jaw_only_pass=bool(peak.min() <= 100),
                             reachable_pass=bool(peak[best] <= 100),
                             peak_um=float(peak[best]), residuals_um=residuals[best].tolist(),
                             jaw_um=JAWS[best].tolist(), pin_um=pins[nearest[best]].tolist(),
                             worst_travel_um=float(travel[best])))
    return rows


def study():
    archive = json.loads(read("workcell-web-400-jaw-grid.json", PARENT))
    names = {r["name"] for r in archive["rows"] if r["error_um"] == ERROR
             and r["jaws"] == "export" and r["status"] == "no_jaw"}
    rows = []
    for name, key, target, mesh, offset, normals, room in fixtures():
        if name not in names:
            continue
        gaps = (room-PINS@normals.T).min(axis=1)
        trials = candidates(target, gaps)
        for point in {tuple(t["pin_um"]) for t in trials}:
            direction = normals[np.argmin(room-normals@point)]
            if approach(mesh, (offset+point+direction*ERROR)*1e-6) is not None:
                raise ValueError("Source pin sweep failed")
        rows.append(dict(name=name, jaws=key, target_um=target.tolist(), trials=trials))
    return dict(schema="daedalus.jaw_subsets.v1", parent_sha256=PARENT, rows=rows,
                residual_order_deg=ANGLES, error_um=ERROR,
                scope="5 µm grid and independent 5 µm endpoint errors. Minimize worst selected "
                      "midpoint residual within 80 µm travel. Signed residuals exclude error. "
                      "Source bore, static checks, no claim of grasp stability.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
