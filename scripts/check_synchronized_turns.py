"""Check whether a 1% change in middle stiffness moves the full-turn peak."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_synchronized_rollers import curve, majority, phase_controls


def local_peak(evaluate, anchor):
    angles = (anchor + np.arange(-50, 51)*.001) % 360
    shares = [evaluate(d) for d in angles]
    j = int(np.argmax(shares))
    return dict(degrees=float(angles[j]), share=shares[j], at_boundary=j in (0, 100))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("synchronized", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    angles = np.arange(prior["samples"])*(360/prior["samples"])
    base, = set(prior["settings"]["stiffness_ratios"])
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        for name, middle in (("source", src[1]), ("web", web), ("registered", registered)):
            lanes = [src[0], middle, src[2]]
            baseline = row["reports"][name]
            def at_angle(deg):
                return float(curve(lanes, axes[group], [deg], prior["settings"])[0])
            if abs(at_angle(baseline["peak_deg"])-baseline["peak_share"]) > 1e-10:
                raise ValueError("Peak replay mismatch")
            cases = []
            for factor in (.99, 1.01):
                settings = dict(prior["settings"], stiffness_ratios=[base, base*factor, base])
                def evaluate(deg):
                    return float(curve(lanes, axes[group], [deg], settings)[0])
                report = majority(curve(lanes, axes[group], angles, settings), evaluate)
                cases.append(dict(middle_factor=factor, local_peak=local_peak(evaluate, report["peak_deg"]),
                                  at_registered_anchor=evaluate(prior["anchor_deg"]), **report))
            results.append(dict(center=i, profile=name, baseline=local_peak(at_angle, baseline["peak_deg"]),
                                cases=cases))
    return dict(job=prior["job"], baseline_settings=prior["settings"], samples=len(angles),
                anchor_deg=prior["anchor_deg"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
