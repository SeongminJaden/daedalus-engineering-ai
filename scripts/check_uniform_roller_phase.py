"""Test majority-load decisions on four interleaved full-turn command grids."""
import json
from pathlib import Path

import numpy as np

from scripts.check_soft_roller_phase import phase_controls, samples, summarize


def interleaved(reference, web, registered, limit):
    groups = []
    for start in range(4):
        rows = [[r for r in series if int(r["command_deg"]) % 4 == start]
                for series in (reference, web, registered)]
        ref, raw, aligned = rows
        a, b = summarize(ref, raw, limit), summarize(ref, aligned, limit)
        groups.append(dict(start_deg=ref[0]["command_deg"], web=a, registered=b,
                           both_majority=sum(x["share"] > .5 and y["share"] > .5
                                             for x, y in zip(raw, aligned, strict=True))))
    return groups


def commands(origin):
    if not 0 <= origin < 1:
        raise ValueError("Grid origin must be in [0, 1) degrees")
    return [j + origin for j in range(360)]


def measure(data, origin=.25):
    grid = commands(origin)
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("soft-peaks", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    offsets = [-.5, 0., .5]
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        settings = row["settings"]
        series = []
        for middle in (src[1], web, registered):
            rows = []
            for command in grid:
                trials = samples([src[0], middle, src[2]], axes[group], command, offsets,
                                 settings["travel_mm"], [settings["stiffness_ratios"]])
                rows.extend(dict(t, command_deg=command) for t in trials)
            series.append(rows)
        results.append(dict(center=i, travel_mm=settings["travel_mm"],
                            stiffness_ratios=settings["stiffness_ratios"],
                            groups=interleaved(*series, prior["limit"])))
    return dict(job=prior["job"], limit=prior["limit"], offsets_deg=offsets,
                grid_step_deg=4, results=results)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", type=float, default=.25, help="First command in degrees, in [0, 1)")
    print(json.dumps(measure(Path("docs/physical_ai"), parser.parse_args().origin), indent=2, allow_nan=False))
