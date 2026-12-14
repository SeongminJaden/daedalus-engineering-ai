"""Compare registered peak rankings with matched original WEB orientations."""
import json
from pathlib import Path

import numpy as np

from scripts.check_outer_imbalance import curve, rates
from scripts.check_synchronized_turns import local_peak
from scripts.compare_roller_rankings import refine_peak
from scripts.refine_roller_sectors import bracket
from scripts.sweep_half_turn import controls, phase_controls


def sector(evaluate, anchor):
    angles = anchor + np.arange(-150, 151)*.01
    shares = np.array([evaluate(deg) for deg in angles])
    mask = shares > .5
    if mask[0] or mask[-1]:
        raise ValueError("Truncated majority interval")
    changes = np.flatnonzero(mask[1:] != mask[:-1])
    if len(changes) not in (0, 2):
        raise ValueError("Multiple majority intervals in one window")
    edges = []
    for j in changes:
        edge = bracket(evaluate, float(angles[j]), float(angles[j+1]), .5, bool(mask[j+1]))
        edges.append((edge["lo_deg"]+edge["hi_deg"])/2)
    result = dict(anchor_deg=anchor, width_deg=edges[1]-edges[0] if edges else 0., edges_deg=edges,
                  max_sample_share=float(shares.max()))
    if edges:
        peak = local_peak(evaluate, angles[shares.argmax()])
        if peak["at_boundary"]:
            raise ValueError("Peak window unresolved")
        result.update(refine_peak(evaluate, peak))
    return result


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("peak-ranking", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    i = prior["center"]
    group = slice(i-1, i+2)
    src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
    web = np.asarray(hulls["decoded"]["xy_mm"][i])
    fit, registered = phase_controls(src[1], web)
    shift = fit["grid"][0]["rotation_deg"]
    corrected = controls(src[1], web)[1]["residual"]
    base, middle, _ = prior["baseline"]["stiffness_ratios"]
    results = []
    for bias in (.01, .019, .03, .04, .05):
        control, = [r for r in prior["results"] if r["bias"] == bias]
        settings = dict(prior["baseline"], stiffness_ratios=rates(base, middle/base, bias))
        reports = {}
        for name, profile in (("source", src[1]), ("web", web), ("center_scale", corrected),
                              ("registered", registered["residual"])):
            def evaluate(deg):
                return float(curve([src[0], profile, src[2]], axes[group], [deg], settings)[0])
            rows = [sector(evaluate, w["anchor_deg"]-(0 if name == "registered" else shift))
                    for w in control["windows"]]
            if name == "registered":
                for a, b in zip(rows, control["windows"], strict=True):
                    if abs(a["width_deg"]-b["width_deg"]) > 1e-6 or abs(a["peak_share"]-b["peak_share"]) > 1e-9:
                        raise ValueError("Registered window mismatch")
            reports[name] = rows
        results.append(dict(bias=bias, settings=settings, reports=reports))
    return dict(job=prior["job"], center=i, shift_deg=shift, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
