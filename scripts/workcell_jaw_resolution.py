"""Separate positioning and travel constraints from grid resolution at four WEB 400 sites."""
import json

import numpy as np
from scipy.spatial import cKDTree

from scripts.workcell_jaw_grid import AXES, BOUND, TRAVEL, approach, fixtures, read
from scripts.workcell_jaw_separation import closest

PARENT = "0b5f646f644d7b4e028dba93cc6dccfb7fc6c3f0ee548a9ddb6cad7937825de8"
ERROR = 5


def disk(radius):
    x, z = np.mgrid[-radius:radius+1, -radius:radius+1]
    inside = x*x+z*z <= radius**2
    return np.column_stack([x[inside], z[inside]])


def fine(jaws, pins):
    """Nearest 1 µm grid pair, breaking equal distances in XZ order."""
    if not len(jaws) or not len(pins):
        raise ValueError("Empty feasible grid")
    distances, _ = cKDTree(pins).query(jaws)
    j = jaws[distances.argmin()]
    return j, pins[((pins-j)**2).sum(axis=1).argmin()]


def study():
    archive = json.loads(read("workcell-web-400-jaw-origins.json", PARENT))
    scenario, = [s for s in archive["scenarios"] if s["error_um"] == ERROR]
    sites = {r["name"]: r["worst"] for r in scenario["rows"]
             if r["jaws"] == "export" and not r["passes"] and r["worst"]["status"] == "travel_limit"}
    jaws, pins = disk(BOUND), disk(20)
    projected = jaws@AXES.T
    rows = []
    for name, key, target, mesh, offset, normals, room in fixtures():
        if key != "export" or name not in sites:
            continue
        jaw = np.vstack([AXES, -AXES]), (100-ERROR+np.r_[target, -target])/1000
        pin = normals, (room-1-ERROR)/1000
        old = sites[name]
        start = np.r_[old["jaw_um"], old["pin_um"]]/1000
        j, p, lo, hi = closest(jaw, pin, start)
        if np.linalg.norm(j)*1000 > BOUND or np.linalg.norm(p)*1000 > 20:
            raise ValueError("Continuous solution outside command radii")
        valid_jaws = jaws[np.max(abs(projected-target), axis=1) <= 100-ERROR]
        valid_pins = pins[np.min(room-pins@normals.T, axis=1) >= 1+ERROR]
        jf, pf = fine(valid_jaws, valid_pins)
        for point in (p*1000, pf):
            direction = normals[np.argmin(room-normals@point)]
            if approach(mesh, (point+offset+direction*ERROR)*1e-6) is not None:
                raise ValueError("Source pin contact at limiting facet")
        lower = lo*1000+2*ERROR-1e-6
        upper = hi*1000+2*ERROR+1e-6
        travel = float(np.linalg.norm(jf-pf)+2*ERROR)
        if lower > travel or travel > old["worst_shift_um"]+1e-8 or lower <= TRAVEL < upper:
            raise ValueError("Unresolved distance bound")
        rows.append(dict(name=name, continuous_jaw_um=(j*1000).tolist(), continuous_pin_um=(p*1000).tolist(),
                         lower_um=lower, upper_um=upper, fine_jaw_um=jf.tolist(), fine_pin_um=pf.tolist(),
                         fine_travel_um=travel, fine_pass=travel<=TRAVEL, continuous_pass=upper<=TRAVEL))
    return dict(schema="daedalus.jaw_resolution.v1", parent_sha256=PARENT, rows=rows,
                scope="5 µm independent endpoint errors, 80 µm travel limit. Continuous supporting "
                      "bounds and 1 µm grid with zero origin. WEB jaws, source pin. Static endpoints.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
