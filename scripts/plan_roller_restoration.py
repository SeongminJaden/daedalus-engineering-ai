"""Minimize the largest placement error at each exact number of restored profiles."""
import json
import math
from pathlib import Path


def optimize(costs):
    """State is the number restored and the preceding two restoration bits."""
    if not costs or any(len(row) != 8 or not all(math.isfinite(c) and c >= 0 for c in row) for row in costs):
        raise ValueError("Expected eight nonnegative finite costs per placement")
    states = {(0, 0): (0., ()), (1, 1): (0., (1,)), (1, 2): (0., (0,)), (2, 3): (0., (0, 1))}
    for index, row in enumerate(costs, 2):
        next_states = {}
        for (count, suffix), (peak, chosen) in states.items():
            for flag in (0, 1):
                window = 2*suffix+flag
                key = (count+flag, window % 4)
                candidate = max(peak, row[window]), chosen+((index,) if flag else ())
                if key not in next_states or candidate < next_states[key]:
                    next_states[key] = candidate
        states = next_states
    return [min(v for (n, _), v in states.items() if n == count)
            for count in range(len(costs)+3)]


def replay(costs, chosen):
    flags = [int(i in chosen) for i in range(len(costs)+2)]
    errors = [row[4*flags[i]+2*flags[i+1]+flags[i+2]] for i, row in enumerate(costs)]
    return dict(peak=max(errors), center=errors.index(max(errors))+1)


def measure(data):
    record = json.loads((data / "workcell-web-400-restoration-costs.json").read_text())
    grid, mid = record["grid"], record["midpoints"]
    plans = []
    for (peak, chosen), (best_midpoint, _) in zip(optimize(grid), optimize(mid), strict=True):
        original = replay(grid, chosen)
        if peak != original["peak"]:
            raise ValueError("Grid replay differs from optimum")
        plans.append(dict(restored=chosen, grid=original, midpoints=replay(mid, chosen),
                          midpoint_optimum=best_midpoint))
    return dict(job=record["job"], centers=len(grid), plans=plans)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
