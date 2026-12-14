"""Common-angle load sharing with no relative roller phase error in job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.refine_roller_sectors import refine
from scripts.sweep_half_turn import controls, curve, phase_controls, summarize


def majority(shares, evaluate):
    # Shares are nonnegative, so distance from zero is the share itself.
    report = summarize(np.zeros_like(shares), shares, 0., .5)
    if report["exceeded"] == len(shares):
        raise ValueError("No sub-majority sample for bracketing")
    intervals = refine(report, evaluate, .5)
    for sector in intervals["sectors"]:
        for edge in (sector["entry"], sector["exit"]):
            for side in ("lo", "hi"):
                edge[side+"_share"] = edge.pop(side+"_error")
    return dict(above_half=report["exceeded"], peak_share=report["peak"]["trial"],
                peak_deg=report["peak"]["degrees"], **intervals)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("relative-phase", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    anchor, = [r for r in prior["results"] if len(set(r["angles_deg"])) == 1]
    settings = dict(travel_mm=anchor["travel_mm"], stiffness_ratios=anchor["stiffness_ratios"],
                    offsets_deg=[0., 0., 0.])
    angles = np.arange(7200)/20
    results = []
    for i in sorted({r["center"] for r in prior["results"]}):
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        reports = {}
        for name, middle in (("source", src[1]), ("web", web),
                             ("center_scale", controls(src[1], web)[1]["residual"]),
                             ("registered", phase_controls(src[1], web)[1]["residual"])):
            lanes = [src[0], middle, src[2]]
            def evaluate(deg):
                return float(curve(lanes, axes[group], [deg], settings)[0])
            values = curve(lanes, axes[group], angles, settings)
            report = majority(values, evaluate)
            if i == anchor["center"]:
                j, = np.flatnonzero(angles == anchor["angles_deg"][1])
                report["share_at_anchor"] = float(values[j])
                if name in anchor["reports"] and abs(values[j]-anchor["reports"][name]["shares"]["both"]) > 1e-10:
                    raise ValueError("Synchronized anchor mismatch")
            reports[name] = report
        results.append(dict(center=i, reports=reports))
    return dict(job=prior["job"], settings=settings, samples=len(angles),
                anchor_deg=anchor["angles_deg"][1], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
