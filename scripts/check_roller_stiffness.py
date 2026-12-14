"""Replay the fixed center-16 control with unequal vertical spring rates."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_compliance import reactions


def samples(profiles, axes, degrees, offsets, travel, rates):
    rows = []
    for errors in product(offsets, repeat=3):
        lanes = []
        for points, center, theta in zip(profiles, (axes-axes[1])*1000,
                                         np.radians(degrees+np.array(errors)), strict=True):
            c, s = np.cos(theta), np.sin(theta)
            lanes.append(center + points @ [[c, s], [-s, c]])
        for ratios in rates:
            share = reactions(lanes, travel, stiffness_ratios=ratios)["shares"][1]
            rows.append(dict(share=share, offsets_deg=errors, stiffness_ratios=ratios))
    return rows


def sweep(profiles, axes, degrees, offsets, travel, rates):
    rows = samples(profiles, axes, degrees, offsets, travel, rates)
    return dict(travel_mm=travel, cases=len(rows), majority=sum(r["share"] > .5 for r in rows),
                misses_by_rate=[sum(r["share"] <= .5 for r in rows[j::len(rates)]) for j in range(len(rates))],
                minimum=min(rows, key=lambda r: r["share"]), maximum=max(rows, key=lambda r: r["share"]))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    control = read("fallback")
    hulls = read("roller-hulls")
    i = control["center"]
    group = slice(i-1, i+2)
    axes = np.asarray(read("roller-width")["axes_xy_m"])[group]
    degrees = control["selection"]["degrees"]
    offsets = read("short-replay")["decoded"]["independent_phase_check"]["offsets_deg"]
    rates = [(1., 1., 1.), *product((.9, 1.1), repeat=3)]
    result = dict(job=control["job"], center=i, degrees=degrees, offsets_deg=offsets, rates=rates)
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != control[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        result[key] = dict(sha256=hulls[key]["sha256"], trials=[
            sweep(profiles, axes, degrees, offsets, travel, rates) for travel in (.4, .6, .8, 1., 1.1)])
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
