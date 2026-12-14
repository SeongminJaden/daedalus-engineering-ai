"""Add command angles for recovered job 400 intervals while keeping the original 38."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from scripts.sweep_half_turn import curve


def augment(eligible, fixed):
    """Solve a finite minimum set cover after crediting all existing commands."""
    pending = [row for row in eligible if not fixed.intersection(row)]
    if any(not row for row in pending):
        raise ValueError("Empty interval cannot be covered")
    if not pending:
        return []
    commands = sorted(set().union(*pending))
    matrix = np.array([[t in row for t in commands] for row in pending], dtype=float)
    solution = milp(np.ones(len(commands)), integrality=1, bounds=Bounds(0, 1),
                    constraints=LinearConstraint(matrix, 1, np.inf),
                    options={"time_limit": 10, "mip_rel_gap": 0.})
    if not solution.success:
        raise ValueError("No verified minimum")
    chosen = [t for t, value in zip(commands, solution.x) if value > .5]
    if len(chosen) != round(solution.fun) or not all(set(chosen).intersection(row) for row in pending):
        raise ValueError("Incomplete cover")
    return chosen


def strongest_cover(options, fixed):
    """Maximize the weakest selected hit among minimum-cardinality extensions."""
    best = augment(options, fixed)
    upper = min(max(row.values()) for row in options)
    levels = sorted({v for row in options for v in row.values() if v <= upper})
    lo, hi = 0, len(levels)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        candidate = augment([{k for k, v in row.items() if v >= levels[mid]} for row in options], fixed)
        if len(candidate) == len(best):
            lo, best = mid, candidate
        else:
            hi = mid
    return best


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, plan, cover = map(read, ("phase-rescan", "command-phases", "command-cover"))
    fixed = {round(t*20) for t in plan["results"][-1]["cumulative_replanned_deg"]}
    hulls, hashes = map(read, ("roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    rows, options = [], []
    for record in prior["results"]:
        if record["web"]["status"] == "no_hit":
            continue
        i = record["center"]
        group = slice(i-1, i+2)
        indices = cover["episodes"][record["episode"]]["indices"]
        start = 10*indices[0]
        ticks = np.arange(start-20, start+10*(len(indices)-1)+21) % 7200
        settings = dict(prior["settings"], offsets_deg=record["offsets_deg"])
        src, web = [curve(profiles[k][group], axes[group], ticks/20, settings)
                    for k in ("source", "decoded")]
        if max(src) > .5 or abs(max(web)-record["web"]["peak"]) > 1e-10:
            raise ValueError("Unmatched source or export")
        eligible = {int(t): float(v) for t, v in zip(ticks, web) if v > .5}
        options.append(eligible)
        rows.append(dict(episode=record["episode"], center=i, offsets_deg=record["offsets_deg"],
                         eligible_deg=[t/20 for t in eligible], existing=bool(fixed.intersection(eligible))))
    extra = strongest_cover(options, fixed)
    for row, eligible in zip(rows, options):
        best = max((fixed | set(extra)).intersection(eligible), key=eligible.get)
        row.update(witness_deg=best/20, middle=eligible[best])
    return dict(job=prior["job"], settings=prior["settings"], fixed_deg=sorted(t/20 for t in fixed),
                extra_deg=[t/20 for t in extra], results=rows)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
