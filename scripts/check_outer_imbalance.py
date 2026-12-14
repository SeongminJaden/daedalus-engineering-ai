"""Exchange stiffness between outer supports at both center-7 load peaks."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve, phase_controls
from scripts.refine_roller_sectors import bracket


def rates(base, middle, bias):
    return [base*(1+bias), base*middle, base*(1-bias)]


def window(evaluate, anchor):
    angles = anchor + np.arange(-100, 101)*.005
    shares = np.array([evaluate(d) for d in angles])
    mask = shares > .5
    if mask[0] or mask[-1]:
        raise ValueError("Majority reaches the window boundary")
    edges = []
    for j in np.flatnonzero(mask[1:] != mask[:-1]):
        edge = bracket(evaluate, float(angles[j]), float(angles[j+1]), .5, bool(mask[j+1]))
        edges.append(dict(lo_deg=edge["lo_deg"], hi_deg=edge["hi_deg"],
                          lo_share=edge["lo_error"], hi_share=edge["hi_error"]))
    widths = [(b["lo_deg"]+b["hi_deg"]-a["lo_deg"]-a["hi_deg"])/2
              for a, b in zip(edges[::2], edges[1::2], strict=True)]
    peak = int(shares.argmax())
    return dict(above_half=int(mask.sum()), max_share=float(shares[peak]),
                max_sample_deg=float(angles[peak]), edges=edges, total_deg=sum(widths))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("synchronized-turns", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    i = 7
    group = slice(i-1, i+2)
    src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
    web = np.asarray(hulls["decoded"]["xy_mm"][i])
    registered = phase_controls(src[1], web)[1]["residual"]
    row, = [r for r in prior["results"] if r["center"] == i and r["profile"] == "registered"]
    baseline, = [c for c in row["cases"] if c["middle_factor"] == 1.01]
    base, = set(prior["baseline_settings"]["stiffness_ratios"])
    results = []
    for bias in (0., -.01, .01, -.05, .05, -.1, .1):
        settings = dict(prior["baseline_settings"], stiffness_ratios=rates(base, baseline["middle_factor"], bias))
        for anchor in (247.5, 292.5):
            reports = {}
            for name, middle in (("source", src[1]), ("web", web), ("registered", registered)):
                def evaluate(deg):
                    return float(curve([src[0], middle, src[2]], axes[group], [deg], settings)[0])
                reports[name] = window(evaluate, anchor)
            results.append(dict(bias=bias, anchor_deg=anchor, settings=settings, reports=reports))
    control = sum(r["reports"]["registered"]["total_deg"] for r in results if r["bias"] == 0.)
    if abs(control-baseline["total_deg"]) > 1e-5:
        raise ValueError("Prior sector width mismatch")
    return dict(job=prior["job"], center=i, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
