"""Cross independent jaw and pin phases on the frozen holdout fixture."""
import json

import numpy as np
from scipy.spatial.distance import cdist

from scripts.workcell_jaw_grid import AXES, BOUND, TRAVEL, choose, fixtures, lattice, load, read
from scripts.workcell_overlay_holdout import FILE, midpoints

PARENT = "cbcd0c37cdb9ade456d28c1350b30a019181ff56c25a3bd6e31f1cb797f2822b"
ERROR = 14


def screen(target, jaws, pins, gaps):
    valid = [p[g >= 1+ERROR] for p, g in zip(pins, gaps, strict=True)]
    if any(len(p) == 0 for p in valid):
        raise ValueError("Expected source pin coverage for every origin")
    points = np.vstack(valid)
    starts = np.cumsum([0]+[len(p) for p in valid[:-1]])
    missing, exceeded, worst = [], {}, {}
    for i, grid in enumerate(jaws):
        feasible = grid[abs(grid@AXES.T-target).max(axis=1)+ERROR <= 100]
        if not len(feasible):
            missing.append(i)
            continue
        nearest = cdist(points, feasible).min(axis=1)
        travel = np.minimum.reduceat(nearest, starts)+2*ERROR
        bad = np.flatnonzero(travel > TRAVEL)
        if bad.size:
            exceeded[str(i)] = bad.tolist()
        j = int(travel.argmax())
        if travel[j] > worst.get("worst_shift_um", -1):
            witness = choose(target, gaps[j], ERROR, jaws=grid, pins=pins[j])
            if not np.isclose(witness["worst_shift_um"], travel[j], rtol=0, atol=1e-10):
                raise ValueError("Nearest pair disagrees with exhaustive search")
            worst = dict(jaw_index=i, pin_index=j, **witness)
    passed = (len(jaws)-len(missing))*len(pins)-sum(map(len, exceeded.values()))
    return dict(passed=passed, no_jaw=missing, travel_limit=exceeded, largest=worst)


def study():
    prior = json.loads(read("workcell-web-400-overlay-holdout.json", PARENT))
    overlay = load(read(FILE, prior["overlay_sha256"]))
    selected = prior["selected"]
    origins = np.array(prior["origins_um"])
    jaws = [lattice(BOUND, o) for o in origins]
    pins = [lattice(40, 2*o)/2 for o in origins]
    sites = {}
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        gaps = [(room-p@normals.T).min(axis=1) for p in pins]
        row = dict(export=screen(target, jaws, pins, gaps))
        if name in selected:
            row["replacement"] = screen(midpoints(overlay, name), jaws, pins, gaps)
        sites[name] = row
    return dict(schema="daedalus.independent_origins.v1", parent_sha256=PARENT,
                origins_um=origins.tolist(), sites=sites,
                scope="25 jaw origins crossed with 25 pin origins per site. Unlisted replacements "
                "retain export supports. Largest travel excludes origins without a jaw command.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
