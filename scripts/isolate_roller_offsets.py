"""Hold the middle angle fixed and independently restore neighbor offsets."""
import json
from pathlib import Path

import numpy as np

from scripts.refine_roller_sectors import bracket
from scripts.sweep_half_turn import curve, phase_controls


def arrangements(angles):
    left, mid, right = angles
    return dict(synchronized=(mid, mid, mid), left_only=(left, mid, mid),
                right_only=(mid, mid, right), both=(left, mid, right))


def contrast(shares):
    return dict(gain=shares["both"]-shares["synchronized"],
                interaction=shares["both"]-shares["left_only"]-shares["right_only"]+shares["synchronized"],
                needs_both=shares["both"] > .5 and
                max(shares[k] for k in ("synchronized", "left_only", "right_only")) <= .5)


def onset(share):
    grid = [share(j/100) > .5 for j in range(101)]
    if grid[0]:
        return dict(status="already_majority")
    transitions = [j for j in range(100) if grid[j] != grid[j+1]]
    if len(transitions) != 1 or not grid[-1]:
        raise ValueError("Expected one sampled majority transition")
    j, = transitions
    edge = bracket(share, j/100, (j+1)/100, .5, True)
    return dict(status="bracketed", low_scale=edge["lo_deg"], high_scale=edge["hi_deg"],
                low_share=edge["lo_error"], high_share=edge["hi_error"])


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("majority-edges", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    results = []
    for i in sorted({c["center"] for c in prior["cases"]}):
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        cache = {}
        seen = set()
        for case in prior["cases"]:
            if case["center"] != i:
                continue
            angles = tuple(case["command_deg"] + d for d in case["offsets_deg"])
            settings = (case["travel_mm"], tuple(case["stiffness_ratios"]))
            if (angles, settings) in seen:
                continue
            seen.add((angles, settings))
            reports = {}
            for name, middle in (("source", src[1]), ("web", web), ("registered", registered)):
                shares = {}
                for label, pose in arrangements(angles).items():
                    key = (name, pose, settings)
                    if key not in cache:
                        witness = dict(case, offsets_deg=pose)
                        cache[key] = float(curve([src[0], middle, src[2]], axes[group], [0.], witness)[0])
                    shares[label] = cache[key]
                reports[name] = dict(shares=shares, **contrast(shares))
            for name, field in (("source", "source"), ("registered", "share")):
                if abs(reports[name]["shares"]["both"]-case[field]) > 1e-10:
                    raise ValueError("Anchor mismatch")
            def scaled_share(scale):
                pose = [angles[1] + scale*(angle-angles[1]) for angle in angles]
                return float(curve([src[0], registered, src[2]], axes[group], [0.],
                                   dict(case, offsets_deg=pose))[0])
            results.append(dict(center=i, angles_deg=angles, onset=onset(scaled_share), travel_mm=settings[0],
                                stiffness_ratios=settings[1], reports=reports))
    if len(results) != prior["distinct_poses"]:
        raise ValueError("Distinct pose count mismatch")
    return dict(job=prior["job"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
