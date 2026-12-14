"""Refine full-turn sampling at W/k = 1.4 mm using archived job 400 profiles."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_roller_rates import check_peak, curve, phase_controls, summarize


def refine(src, middle, axes, settings, angles, reference, baseline, limit):
    trial = curve([src[0], middle, src[2]], axes, angles, settings)
    coarse = summarize(reference[::4], trial[::4], float(angles[0]), limit)
    if (coarse["exceeded"] != baseline["exceeded"] or
            abs(coarse["peak"]["difference"]-baseline["peak"]["difference"]) > 1e-10):
        raise ValueError("Coarse grid replay mismatch")
    fine = summarize(reference, trial, float(angles[0]), limit)
    local = check_peak(src, middle, axes, settings, fine["peak"], limit)
    return dict(fine=fine, local=local)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("full-turn-rates", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    start = prior["start_deg"]
    angles = start + np.arange(5760)*.0625
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        case, = [r for r in row["cases"] if r["travel_mm"] == 1.4]
        settings = {k: case[k] for k in ("travel_mm", "offsets_deg", "stiffness_ratios")}
        reference = curve(src, axes[group], angles, settings)
        reports = {name: refine(src, middle, axes[group], settings, angles, reference,
                                case[name], prior["limit"])
                   for name, middle in (("web", web), ("registered", registered))}
        results.append(dict(center=i, settings=settings, reports=reports))
    return dict(job=prior["job"], limit=prior["limit"], start_deg=start, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
