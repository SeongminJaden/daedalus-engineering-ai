"""Vary support stiffness at the synchronized registered peak in WEB job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve, phase_controls


def ratios(mode, rate, base):
    if mode == "common":
        return [rate]*3
    if mode == "middle":
        return [base, rate, base]
    if mode == "outer":
        return [rate, base, rate]
    raise ValueError("Unknown stiffness control")


def transitions(share, base):
    rates = np.linspace(.9, 1.2, 61).tolist()
    values = [share(r) for r in rates]
    edges = []
    for i, (a, b) in enumerate(zip(values, values[1:])):
        if (a > .5) == (b > .5):
            continue
        lo, hi = rates[i:i+2]
        for _ in range(16):
            mid = (lo+hi)/2
            if (share(mid) > .5) == (a > .5):
                lo = mid
            else:
                hi = mid
        edges.append(dict(low=lo, high=hi, low_share=share(lo), high_share=share(hi)))
    return dict(low_rate_share=values[0], baseline_share=share(base), high_rate_share=values[-1],
                majority_count=sum(x > .5 for x in values), edges=edges)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("synchronized", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    settings = prior["settings"]
    base, = set(settings["stiffness_ratios"])
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        peak = row["reports"]["registered"]
        degree = peak["peak_deg"]
        cases = []
        for mode in ("common", "middle", "outer"):
            reports = {}
            for name, middle in (("source", src[1]), ("web", web), ("registered", registered)):
                def share(rate):
                    witness = dict(settings, stiffness_ratios=ratios(mode, rate, base))
                    return float(curve([src[0], middle, src[2]], axes[group], [degree], witness)[0])
                reports[name] = transitions(share, base)
            if abs(reports["registered"]["baseline_share"]-peak["peak_share"]) > 1e-10:
                raise ValueError("Peak replay mismatch")
            cases.append(dict(mode=mode, reports=reports))
        results.append(dict(center=i, degrees=degree, cases=cases))
    return dict(job=prior["job"], settings=settings, rate_start=.9, rate_end=1.2, samples=61, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
