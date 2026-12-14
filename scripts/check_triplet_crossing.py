"""Bracket the center 3 majority transition and vary one support at a time."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def screen(sample):
    angles = np.linspace(175., 175.5, 51)
    shares = sample(angles)
    if shares.shape != angles.shape or not np.isfinite(shares).all():
        raise ValueError("Expected finite shares on the entire grid")
    hits = shares > .5
    transitions = []
    for i in np.flatnonzero(hits[:-1] != hits[1:]):
        lo, hi = float(angles[i]), float(angles[i+1])
        for _ in range(10):
            mid = (lo + hi) / 2
            value = sample([mid])[0]
            if not np.isfinite(value):
                raise ValueError("Nonfinite refinement")
            if (value > .5) == hits[i]:
                lo = mid
            else:
                hi = mid
        transitions.append(dict(bounds_deg=[lo, hi], from_majority=bool(hits[i])))
    return dict(first=float(shares[0]), last=float(shares[-1]),
                majorities=int(hits.sum()), transitions=transitions)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-phase", "roller-hulls", "stiffness"))
    group = slice(2, 5)
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    lanes = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        lanes[key] = list(map(np.asarray, hulls[key]["xy_mm"][group]))
    results = []
    for support, percent in [(None, 0)] + [(i, p) for i in range(3) for p in (-3, -1, 1, 3)]:
        rates = list(prior["settings"]["stiffness_ratios"])
        if support is not None:
            rates[support] *= 1 + percent / 100
        settings = dict(prior["settings"], stiffness_ratios=rates)
        row = dict(support=support, change_pct=percent, rates=rates)
        for key, profiles in lanes.items():
            row[key] = screen(lambda angles: curve(profiles, axes[group], angles, settings))
        results.append(row)
    anchor = next(r for r in prior["results"] if r["center"] == 3 and r["degrees"] == 175.)
    if abs(results[0]["decoded"]["first"] - anchor["synchronized"]) > 1e-10:
        raise ValueError("Center 3 baseline changed")
    return dict(job=prior["job"], center=3, settings=prior["settings"],
                grid_deg=[175., 175.5, .01], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
