"""Shift a common command grid across the paired source and WEB fixtures."""
from itertools import product
import json

import numpy as np

from scripts.workcell_jaw_grid import BOUND, STEP, choose, fixtures, lattice, read

PARENT = "16b7c3c3e14b0cad856258679105269d5f7df4ba2f262af165f9f3a55f849908"


def scenario(error):
    prior = json.loads(read("workcell-web-400-jaw-grid.json", PARENT))
    baseline = {(r["name"], r["jaws"]): r for r in prior["rows"] if r["error_um"] == error}
    grids = {}
    for origin in product(range(STEP), repeat=2):
        jaws = lattice(BOUND, origin)
        grids[origin] = dict(jaws=jaws, pins=lattice(20, origin))
    counts = {key: np.zeros(len(grids), dtype=int) for key in ("source", "export")}
    rows = []
    for name, key, target, _, _, normals, room in fixtures():
        trials = []
        for origin, grid in grids.items():
            gaps = (room-grid["pins"]@normals.T).min(axis=1)
            result = choose(target, gaps, error, **grid)
            if origin == (0, 0) and any(baseline[name, key][k] != v for k, v in result.items()):
                raise ValueError("Zero-origin replay changed")
            trials.append(dict(origin_um=list(origin), **result))
        passed = np.array([r["status"] == "pass" for r in trials])
        counts[key] += passed
        worst = max(trials, key=lambda r: r.get("worst_shift_um", float("inf")))
        rows.append(dict(name=name, jaws=key, passes=int(passed.sum()), worst=worst,
                         failures=[r["origin_um"] for r in trials if r["status"] != "pass"]))
    return dict(error_um=error, rows=rows, origins_um=list(map(list, grids)),
                passes={k:v.tolist() for k,v in counts.items()})


def study():
    return dict(schema="daedalus.jaw_origins.v1", parent_sha256=PARENT,
                scenarios=[scenario(e) for e in (0, 2, 5)],
                scope="One common XZ origin for both operations and all sites, 5 µm pitch and independent "
                      "error disks. Commands reselected per origin. Finite phases, static facet checks.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
