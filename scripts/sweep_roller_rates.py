"""Full-turn sensitivity of WEB and registered middle profiles to support rates."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve, phase_controls, summarize


def compare_curves(ref, web, registered, start, limit):
    raw = np.abs(web-ref) > limit
    corrected = np.abs(registered-ref) > limit
    return dict(web=summarize(ref, web, start, limit),
                registered=summarize(ref, registered, start, limit),
                both=int(np.count_nonzero(raw & corrected)),
                web_only=int(np.count_nonzero(raw & ~corrected)),
                registered_only=int(np.count_nonzero(corrected & ~raw)))


def check_peak(src, registered, axes, settings, peak, limit):
    angles = peak["degrees"] + np.arange(-100, 101)*.0025
    ref = curve(src, axes, angles, settings)
    trial = curve([src[0], registered, src[2]], axes, angles, settings)
    error = np.abs(trial-ref)
    if abs(error[100]-peak["difference"]) > 1e-10:
        raise ValueError("Peak replay mismatch")
    j = int(error.argmax())
    hits = angles[error > limit]
    return dict(samples=len(angles), step_deg=.0025, exceeded=len(hits),
                first_deg=float(hits[0]) if len(hits) else None,
                last_deg=float(hits[-1]) if len(hits) else None,
                peak=dict(degrees=float(angles[j]), difference=float(error[j]),
                          source=float(ref[j]), trial=float(trial[j])))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("full-turn", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    start = prior["start_deg"]
    angles = start + np.arange(1440)*.25
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        fit, variants = phase_controls(src[1], web)
        if fit["grid"][0]["rotation_deg"] != row["rotation_deg"]:
            raise ValueError("Unexpected angular registration")
        cases = []
        for travel, rates in ((.8, [.9]*3), (.8, [1.1, .9, 1.1]), (.8, [.9, 1.1, .9]),
                              (1.1, [1.1]*3), (1.4, [1.1]*3)):
            settings = dict(travel_mm=travel, stiffness_ratios=rates, offsets_deg=row["witness"]["offsets_deg"])
            curves = [curve([src[0], middle, src[2]], axes[group], angles, settings)
                      for middle in (src[1], web, variants["residual"])]
            case = dict(**settings, **compare_curves(*curves, start, prior["limit"]))
            if travel == 1.1:
                case["registered_local"] = check_peak(src, variants["residual"], axes[group],
                                                      settings, case["registered"]["peak"], prior["limit"])
            cases.append(case)
        results.append(dict(center=i, cases=cases))
    return dict(job=prior["job"], limit=prior["limit"], start_deg=start, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
