"""Construct a finite cover of continuous command phases on the frozen fixture."""
from itertools import product
import json

import numpy as np
from scipy.optimize import linprog

from scripts.workcell_independent_origins import ERROR, FILE, PARENT as HOLDOUT, midpoints
from scripts.workcell_jaw_grid import AXES, BOUND, STEP, TRAVEL, fixtures, lattice, load, read

PARENT = "601058a0f8d183baa28a0676a2eeacb5796764bfeecb8b1e8fe71a10bd81d1b9"
PIN_HALF = 1.25
SIGNS = np.array(list(product((-1, 1), repeat=2)))
EPS = 1e-8


def cover(target, center, depth=6):
    # A leaf fixes integer jaw indices throughout its closed square of phases.
    leaves, unresolved = [], []

    def visit(origin, half, remaining):
        candidates = lattice(BOUND, origin)
        peak = (abs(candidates@AXES.T-target)+half*abs(AXES).sum(axis=1)).max(axis=1)+ERROR
        radius = np.linalg.norm(abs(candidates)+half, axis=1)
        travel = np.linalg.norm(abs(candidates-center)+half+PIN_HALF, axis=1)+2*ERROR
        valid = np.flatnonzero((peak < 100-EPS) & (radius < BOUND-EPS) & (travel < TRAVEL-EPS))
        box = dict(phase_center_um=origin.tolist(), half_width_um=half)
        if len(valid):
            i = valid[travel[valid].argmin()]
            leaves.append(dict(**box, jaw_center_um=candidates[i].tolist(),
                               peak_um=float(peak[i]), travel_um=float(travel[i])))
        elif remaining:
            for child in origin+SIGNS*half/2:
                visit(child, half/2, remaining-1)
        else:
            unresolved.append(box)

    visit(np.full(2, STEP/2), STEP/2, depth)
    return dict(leaves=leaves, unresolved=unresolved)


def study():
    parent = json.loads(read("workcell-web-400-independent-origins.json", PARENT))
    if parent["parent_sha256"] != HOLDOUT:
        raise ValueError("Holdout lineage changed")
    prior = json.loads(read("workcell-web-400-overlay-holdout.json", HOLDOUT))
    overlay = load(read(FILE, prior["overlay_sha256"]))
    sites = {}
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        if name in prior["selected"]:
            target = midpoints(overlay, name)
        lp = linprog([0, 0, -1], A_ub=np.column_stack((normals, np.ones(len(room)))),
                     b_ub=room, bounds=(None, None))
        if not lp.success:
            raise ValueError("Missing pin center")
        center = lp.x[:2]
        gap = float(min(room-normals@center-abs(normals).sum(axis=1)*PIN_HALF)-ERROR)
        if gap <= 1+EPS or np.linalg.norm(abs(center)+PIN_HALF) >= 20-EPS:
            raise ValueError("Uncertified pin rounding box")
        sites[name] = dict(pin_center_um=center.tolist(), pin_gap_um=gap, **cover(target, center))
    if sites.keys() != parent["sites"].keys():
        raise ValueError("Changed site set")
    return dict(schema="daedalus.phase_cover.v1", parent_sha256=PARENT, sites=sites,
                scope="Independent continuous origins for 5 µm jaws and 2.5 µm pins. "
                "Fixed source pin facets, frozen jaw overlay and 14 µm endpoint disks. "
                "Conservative floating-point bounds. Unresolved cells do not imply failure.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
