"""Compare orthogonal jaw acceptance to four directions under common grid shifts."""
import json

import numpy as np

from scripts.workcell_jaw_grid import AXES, BOUND, choose, fixtures, lattice, read

ORIGINS = "0b5f646f644d7b4e028dba93cc6dccfb7fc6c3f0ee548a9ddb6cad7937825de8"
SUBSETS = "55e249ccdab0186f536d4ac4212808e37b3792760e2eb406762fe430ab1be684"


def study():
    prior = json.loads(read("workcell-web-400-jaw-origins.json", ORIGINS))
    reference = json.loads(read("workcell-web-400-jaw-subsets.json", SUBSETS))
    error = reference["error_um"]
    baseline, = [s for s in prior["scenarios"] if s["error_um"] == error]
    sites = {(r["name"], r["jaws"]):r for r in baseline["rows"]}
    controls = {(r["name"], r["jaws"]): t["reachable_pass"] for r in reference["rows"]
                for t in r["trials"] if t["angles_deg"] == [0, 90]}
    origins = baseline["origins_um"]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    rows = []
    for name, key, target, _, _, normals, room in fixtures():
        site = sites[name, key]
        trials = []
        for origin, (jaws, pins) in zip(origins, grids, strict=True):
            gaps = (room-pins@normals.T).min(axis=1)
            trial = choose(target[::2], gaps, error, jaws=jaws, pins=pins, axes=AXES[::2])
            passed = trial["status"] == "pass"
            if origin not in site["failures"] and not passed:
                raise ValueError("Removing constraints cannot eliminate a feasible command")
            if origin == [0, 0] and controls.get((name, key), passed) != passed:
                raise ValueError("Orthogonal control mismatch")
            trials.append(dict(origin_um=origin, **trial))
        failures = [t["origin_um"] for t in trials if t["status"] != "pass"]
        worst = max(trials, key=lambda t: t.get("worst_shift_um", float("inf")))
        rows.append(dict(name=name, jaws=key, four_passes=site["passes"],
                         pair_passes=len(origins)-len(failures), failures=failures, worst=worst))
    totals = {k:[sum(o not in r["failures"] for r in rows if r["jaws"] == k)
                 for o in origins] for k in baseline["passes"]}
    return dict(schema="daedalus.jaw_orthogonal.v1", origins_sha256=ORIGINS, subsets_sha256=SUBSETS,
                origins_um=origins, pair_totals=totals, rows=rows,
                scope="Minimum travel among commands meeting 0° and 90° jaw limits. Same 5 µm "
                      "grid, 5 µm error disks, 80 µm travel limit and source pin. Static screens only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
