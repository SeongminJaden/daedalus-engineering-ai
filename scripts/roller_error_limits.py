"""Find the fewest original profiles needed to meet a peak error limit on both grids."""
import json
import math
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import mixed_profiles
from scripts.plan_roller_restoration import optimize, replay


def feasible(costs, limit):
    """Count valid paths and intersect their restored roller sets at every budget."""
    if not math.isfinite(limit) or limit < 0:
        raise ValueError("Expected a finite nonnegative error limit")
    states = {(i.bit_count(), i): (1, i) for i in range(4)}
    for row in costs:
        following = {}
        for (count, suffix), (paths, common) in states.items():
            for bit in (0, 1):
                window = 2*suffix+bit
                if row[window] > limit:
                    continue
                key = (count+bit, window % 4)
                total, mask = following.get(key, (0, -1))
                following[key] = total+paths, mask & (2*common+bit)
        states = following
    if not states:
        return None
    minimum = min(n for n, _ in states)
    count = 0
    mask = -1
    for (n, _), (paths, common) in states.items():
        if n == minimum:
            count += paths
            mask &= common
    size = len(costs)+2
    return dict(minimum=minimum, choices=count,
                required_at_minimum=[i for i in range(size) if mask & (1 << (size-i-1))])


def validate(data, record, plans, *, offset=.25):
    """Replay selected assignments at shifted angles without changing the plans."""
    hulls = json.loads((data / "workcell-web-400-roller-hulls.json").read_text())
    axes = np.asarray(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != record[key+"_sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    if len(axes) != len(record["grid"])+2:
        raise ValueError("Unexpected number of axes")
    angles = np.arange(0., 360., record["step_deg"])+record["step_deg"]*offset
    for i in range(1, len(axes)-1):
        group = slice(i-1, i+2)
        ids = (i-1, i, i+1)
        cache = {}
        def shares(web):
            if web not in cache:
                lanes = mixed_profiles(ids, profiles["source"][group], profiles["decoded"][group], web)
                cache[web] = np.array([samples(lanes, axes[group], angle, [0.], record["travel_mm"],
                                        [record["stiffness_ratios"]])[0]["share"] for angle in angles])
            return cache[web]
        original = shares(())
        for plan in plans:
            diff = abs(shares(tuple(j for j in ids if j not in plan["selected"]))-original)
            j = int(diff.argmax())
            if "validation" not in plan or diff[j] > plan["validation"]["peak"]:
                plan["validation"] = dict(center=i, degrees=float(angles[j]), peak=float(diff[j]),
                                          passed=bool(diff[j] <= plan["limit"]))


def measure(data):
    record = json.loads((data / "workcell-web-400-restoration-costs.json").read_text())
    grid, mid = record["grid"], record["midpoints"]
    costs = [[max(a, b) for a, b in zip(x, y, strict=True)] for x, y in zip(grid, mid, strict=True)]
    plans = optimize(costs)
    rows = []
    for limit in (.25, .24, .23, .22, .21, .20, .15, .11, .10):
        result = feasible(costs, limit)
        peak, chosen = next(plan for plan in plans if plan[0] <= limit)
        if len(chosen) != result["minimum"] or peak != replay(costs, chosen)["peak"]:
            raise ValueError("Minimum count or peak disagrees with minimax plan")
        rows.append(dict(limit=limit, **result, selected=chosen, peak=peak))
    validate(data, record, rows)
    return dict(job=record["job"], centers=len(grid), limits=rows)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
