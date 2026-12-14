"""Vary reference travel and local support rates at frozen restoration witnesses."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import mixed_profiles


def compare(source, hybrid, limit):
    rows = []
    for ref, trial in zip(source, hybrid, strict=True):
        if any(ref[k] != trial[k] for k in ("offsets_deg", "stiffness_ratios")):
            raise ValueError("Mismatched phase or stiffness control")
        rows.append(dict(offsets_deg=ref["offsets_deg"], stiffness_ratios=ref["stiffness_ratios"],
                         source=ref["share"], hybrid=trial["share"],
                         difference=abs(ref["share"]-trial["share"])))
    return dict(pairs=len(rows), exceeded=sum(r["difference"] > limit for r in rows),
                worst=max(rows, key=lambda r: r["difference"]))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, rates, hulls = map(read, ("phase-holdout", "stiffness", "roller-hulls"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != rates[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    trials = []
    for case in prior["cases"]:
        if case["variant"] != "center_control":
            continue
        peak = case["worst"]
        i = peak["center"]
        group = slice(i-1, i+2)
        ids = (i-1, i, i+1)
        source = profiles["source"][group]
        mixed = mixed_profiles(ids, source, profiles["decoded"][group], set(ids)-set(case["selected"]))
        for travel in (.8, 1.1, 1.4):
            ref, trial = [samples(p, axes[group], peak["degrees"], prior["offsets_deg"],
                                  travel, rates["rates"]) for p in (source, mixed)]
            if travel == 1.1:
                for rows, key in ((ref, "source"), (trial, "hybrid")):
                    control, = [r for r in rows if list(r["offsets_deg"]) == peak["offsets_deg"]
                                and r["stiffness_ratios"] == [1.1, .9, 1.1]]
                    if abs(control["share"]-peak[key]) > 1e-10:
                        raise ValueError("Archived witness changed")
            by_rate = [compare(ref[j::len(rates["rates"])], trial[j::len(rates["rates"])],
                               case["limit"])["exceeded"] for j in range(len(rates["rates"]))]
            trials.append(dict(exceeded_by_rate=by_rate, limit=case["limit"], center=i, degrees=peak["degrees"], travel_mm=travel,
                               **compare(ref, trial, case["limit"])))
    return dict(job=prior["job"], rates=rates["rates"], offsets_deg=prior["offsets_deg"], trials=trials)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
