"""Choose a seventh measurement for the missed job 400 roller placement."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_phase import at_angles


def middle(profiles, axes, offsets, travel, angles):
    lanes = []
    for points, theta in zip(profiles, np.radians(offsets), strict=True):
        c, s = np.cos(theta), np.sin(theta)
        lanes.append(points @ [[c, s], [-s, c]])
    return at_angles(lanes, (axes-axes[1])*1000, travel, angles)[:, 1]


def choose(profiles, axes, offsets, travel, step_count=144):
    angles = np.arange(step_count)*(360./step_count)
    shares = middle(profiles, axes, offsets, travel, angles)
    best = int(np.argmax(shares))
    if shares[best] <= .5:
        raise ValueError("No majority on the search grid")
    return dict(degrees=float(angles[best]), peak=float(shares[best]),
                qualifying=int((shares > .5).sum()), samples=step_count)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    hulls, report, record = map(read, ("roller-hulls", "precision", "short-replay"))
    coarse, = [r for r in report["decoded"]["cases"] if r["grid_um"] == 100]
    miss, = coarse["witnesses"]
    if max(miss["rounded"]) > .5:
        raise ValueError("Expected a missed case")
    i = miss["center"]
    group = slice(i-1, i+2)
    axes = np.array(read("roller-width")["axes_xy_m"])[group]
    ref = record["decoded"]["independent_phase_check"]
    travel, offsets = ref["full_load_travel_mm"], ref["offsets_deg"]
    profiles = hulls["decoded"]["xy_mm"][group]
    rounded = [np.rint(np.asarray(p, dtype=float)*10)/10 for p in profiles]
    selection = choose(rounded, axes, miss["offsets_deg"], travel)
    result = dict(job=record["job"], center=i, offsets_deg=miss["offsets_deg"],
                  full_load_travel_mm=travel, selection=selection)
    for key in ("source", "decoded"):
        digest = hulls[key]["sha256"]
        if digest != report[key]["sha256"] or digest != record[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        checks = []
        for grid in (0, 1, 10, 100):
            units = 1000/grid if grid else None
            local = [np.rint(p*units)/units for p in profiles] if grid else profiles
            shares = [float(middle(local, axes, errors, travel, [selection["degrees"]])[0])
                      for errors in product(offsets, repeat=3)]
            checks.append(dict(grid_um=grid, majority_cases=sum(v > .5 for v in shares),
                               minimum_share=min(shares), maximum_share=max(shares)))
        result[key] = dict(sha256=digest, cases_per_grid=len(shares), checks=checks)
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
