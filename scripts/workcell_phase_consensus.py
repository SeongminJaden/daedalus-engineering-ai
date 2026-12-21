"""Compare fixed phase votes with independent surface gaps at two registered bores."""
from collections import Counter
from hashlib import sha256
import argparse
import json

import numpy as np

from scripts.workcell_bore_translation import pin_gap, verdict
from scripts.workcell_pin_phase import ROOT, PHASES, bounds, grids, load, sample

LAYOUT_SHA = "97c253d55a38da1405ad83940583460db95a3e2eca6e96f646d1347411ebff2e"
PHASE_SHA = "f2d01c1d8b61c0c3aa5b493341c12af9f096936e44c30d3665cc56860cadb6f7"
DIRECTIONS = {"X": (1, 0), "Z": (0, 1), "XZ": (1, 1), "X-Z": (1, -1)}


def votes(reference, observed):
    if any(x.shape != (9, 4, 25) or not np.isfinite(x).all() for x in (reference, observed)):
        raise ValueError("Expected nine complete four-pixel observations")
    mismatch = abs(observed.mean(axis=2)-reference.mean(axis=2)) > .0005
    flagged = mismatch.any(axis=1)
    return dict(center=bool(flagged[PHASES.index((0, 0))]), count=int(flagged.sum()),
                per_pixel=mismatch.sum(axis=0).tolist())


def measure(original, shared, node, rows, *, grid=None, score=votes):
    center = bounds(original, node).mean(axis=0)[[0, 2]]
    points = [(node, *center)]
    if grid is None:
        grid = grids()
    def depths(scene):
        return sample(scene, points=points, offsets=grid)[0].reshape(9, -1, 25)
    reference = depths(original)
    scene = load(shared)
    pose, key = scene.graph[node]
    results = []
    for row in rows:
        direction = DIRECTIONS[row["direction"]]
        distance = row["signed_distance_um"]
        target = pose.copy()
        target[[0, 2], 3] += np.array(direction)*distance*1e-6 / np.linalg.norm(direction)
        scene.graph.update(frame_to=node, matrix=target, geometry=key)
        gap = pin_gap(original, scene, node)
        if "gap_um" in row and abs(gap - row["gap_um"]) > .15:
            raise ValueError("Reference axis discrepancy exceeds the source reuse tolerance")
        results.append(dict(node=node, direction=row["direction"], signed_distance_um=distance,
                            gap_um=gap, **score(reference, depths(scene))))
    return results


def study(*, boundary=False):
    layout = (ROOT / "workcell-bore-probe-layout-v1.json").read_bytes()
    phase = (ROOT / "workcell-pin-phase-400.json").read_bytes()
    if sha256(layout).hexdigest() != LAYOUT_SHA or sha256(phase).hexdigest() != PHASE_SHA:
        raise ValueError("Unexpected control archive")
    source = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    if sha256(source).hexdigest() != json.loads(phase)["source_sha256"] or sha256(shared).hexdigest() != json.loads(layout)["source_sha256"]:
        raise ValueError("Unexpected scene digest")
    original = load(source)
    cases = json.loads(layout)["cases"]
    if boundary:
        parent = (ROOT / "workcell-phase-consensus-v1.json").read_bytes()
        if sha256(parent).hexdigest() != "7e0b6abcdf02480b11e53baa0a46c0de8f50459611b9e5c5e56a25e18178e117":
            raise ValueError("Changed coarse calibration")
        steps = [dict(direction=d, signed_distance_um=sign*magnitude)
                 for d in DIRECTIONS for magnitude in range(11, 20) for sign in (-1, 1)]
        cases = dict.fromkeys(cases, steps)
    rows = [r for node, shifts in cases.items() for r in measure(original, shared, node, shifts)]
    rules = dict(center=lambda r:r["center"], majority=lambda r:r["count"] >= 5, unanimous=lambda r:r["count"] == 9)
    totals = {}
    for group, directions in (("axial", ("X", "Z")), ("diagonal", ("XZ", "X-Z"))):
        subset = [r for r in rows if r["signed_distance_um"] and r["direction"] in directions]
        totals[group] = {key: dict(Counter(verdict(r["gap_um"], flag(r)) for r in subset))
                         for key, flag in rules.items()}
    result = dict(schema="daedalus.workcell_phase_consensus.v1", layout_sha256=LAYOUT_SHA, phase_sha256=PHASE_SHA,
                phases_xz_um=PHASES, depth_limit_mm=.5, totals=totals, rows=rows,
                scope="Local displacements. Original expanded axes and translated shared mesh. Zero controls excluded.")
    if boundary:
        result.update(schema="daedalus.workcell_phase_boundary.v1", parent_sha256=sha256(parent).hexdigest(),
                      scope="Local translations at 11 through 19 micrometres. Fixed nine-phase unanimity rule.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary", action="store_true")
    print(json.dumps(study(boundary=parser.parse_args().boundary), indent=2, allow_nan=False))
