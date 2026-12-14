"""Independent three-contact equilibrium for the center 3 WEB transition."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG


def solve(lanes, rates, travel):
    """Enumerate candidate contacts and solve force and moment simultaneously."""
    limit = np.tan(np.deg2rad(MAX_PITCH_DEG))
    choices = []
    for x, y in (lane.T for lane in lanes):
        peak = y.argmax()
        choices.append(np.flatnonzero(y[peak] - y <= limit * abs(x - x[peak])))
    for indices in product(*choices):
        x, y = np.array([lane[i] for lane, i in zip(lanes, indices)]).T
        a = np.column_stack((np.ones(3), x))
        k = np.asarray(rates)
        height, slope = np.linalg.solve(a.T @ (k[:, None] * a), a.T @ (k*y) - [travel, 0])
        compression = y - height - slope*x
        if abs(slope) > limit or min(compression) <= 0:
            continue
        if max(abs(x)) > HALF_LENGTH * 1000 / np.hypot(1, slope):
            continue
        gaps = [height + d + slope*u - v for (u, v), d in zip((p.T for p in lanes), compression)]
        if min(map(min, gaps)) < -1e-10:
            continue
        shares = k * compression / travel
        return dict(indices=list(map(int, indices)), xy_mm=np.column_stack((x, y)).tolist(),
                    shares=shares.tolist(), pitch_deg=float(np.rad2deg(np.arctan(slope))),
                    runner_up_gap_mm=[float(np.partition(g, 1)[1]) for g in gaps])
    raise ValueError("No three-vertex equilibrium")


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-crossing", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    i = prior["center"]
    group = slice(i - 1, i + 2)
    baseline = prior["results"][0]
    bounds = baseline["decoded"]["transitions"][0]["bounds_deg"]
    results = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles = hulls[key]["xy_mm"][group]

        def at(angle, rates):
            c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
            lanes = [np.asarray(p) @ [[c, s], [-s, c]] + 1000 * (axis - axes[i])
                     for p, axis in zip(profiles, axes[group])]
            return solve(lanes, rates, prior["settings"]["travel_mm"])

        start, end, step = prior["grid_deg"]
        grid = np.linspace(start, end, round((end-start)/step)+1)
        for row in prior["results"]:
            shares = [at(t, row["rates"])["shares"][1] for t in grid]
            if sum(v > .5 for v in shares) != row[key]["majorities"]:
                raise ValueError("Grid count changed")
            for change in row[key]["transitions"]:
                sides = [at(t, row["rates"])["shares"][1] > .5 for t in change["bounds_deg"]]
                if sides != [change["from_majority"], not change["from_majority"]]:
                    raise ValueError("Bracket changed")
        results[key] = [dict(degrees=t, **at(t, baseline["rates"])) for t in [start, *bounds, end]]
    return dict(job=prior["job"], center=i, settings=prior["settings"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
