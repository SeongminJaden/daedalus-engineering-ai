"""Locate changes in which angular window governs at center 7 of job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.check_outer_imbalance import curve, phase_controls, rates, window
from scripts.check_synchronized_turns import local_peak


def crossings(rows, metric):
    changes = []
    for left, right in zip(rows, rows[1:]):
        if (left[metric] > 0) != (right[metric] > 0):
            changes.append([left["bias"], right["bias"]])
    return changes


def refine_peak(evaluate, peak):
    angles = peak["degrees"] + np.arange(-50, 51)*.00002
    shares = [evaluate(deg) for deg in angles]
    j = int(np.argmax(shares))
    if j in (0, len(shares)-1):
        raise ValueError("Unresolved fine peak")
    return dict(peak_deg=float(angles[j]), peak_share=shares[j])


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("outer-imbalance", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    i = prior["center"]
    group = slice(i-1, i+2)
    lanes = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
    lanes[1] = phase_controls(lanes[1], np.asarray(hulls["decoded"]["xy_mm"][i]))[1]["residual"]
    controls = sorted((r for r in prior["results"] if r["bias"] == 0.), key=lambda r:r["anchor_deg"])
    first, second = controls
    settings = first["settings"]
    base, middle, _ = settings["stiffness_ratios"]
    rows = []
    for j in range(10, 51):
        bias = j/1000
        witness = dict(settings, stiffness_ratios=rates(base, middle/base, bias))
        def evaluate(deg):
            return float(curve(lanes, axes[group], [deg], witness)[0])
        peaks = []
        for control in (first, second):
            anchor = control["anchor_deg"]
            result = window(evaluate, anchor)
            if len(result["edges"]) != 2:
                raise ValueError("Expected one majority interval per window")
            peak = local_peak(evaluate, result["max_sample_deg"])
            if peak["at_boundary"]:
                raise ValueError("Unresolved peak")
            if j in (10, 50):
                old, = [r for r in prior["results"] if r["bias"] == bias and r["anchor_deg"] == anchor]
                if abs(result["total_deg"]-old["reports"]["registered"]["total_deg"]) > 1e-6:
                    raise ValueError("Width control mismatch")
            peaks.append(dict(anchor_deg=anchor, coarse_peak_share=peak["share"], **refine_peak(evaluate, peak),
                              width_deg=result["total_deg"]))
        a, b = peaks
        rows.append(dict(bias=bias, windows=peaks, coarse_difference=b["coarse_peak_share"]-a["coarse_peak_share"],
                         peak_difference=b["peak_share"]-a["peak_share"],
                         width_difference_deg=b["width_deg"]-a["width_deg"]))
    return dict(job=prior["job"], center=i, baseline=settings, results=rows,
                peak_switches=crossings(rows, "peak_difference"), coarse_switches=crossings(rows, "coarse_difference"),
                width_switches=crossings(rows, "width_difference_deg"))


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
