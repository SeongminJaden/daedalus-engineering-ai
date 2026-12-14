"""Test frozen restoration plans at archived peak angles with independent local phases."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import mixed_profiles


def witnesses(plans):
    return sorted({row["degrees"] for plan in plans
                   for row in [*plan["attempts"], plan["prior_validation"], plan["validation"]]})


def holdout_angles(peaks):
    """Sample one new position per 15° sector and bracket each known peak."""
    uniform = {15*i+.3125 for i in range(24)}
    neighbors = {(p+d) % 360 for p in peaks for d in (-.3125, .3125)}
    return sorted(uniform | neighbors)


def measure(data, *, holdout=False):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    plans = read("refined-limits")["plans"]
    angles = witnesses(plans)
    if holdout:
        angles = holdout_angles(angles)
    hulls, record = read("roller-hulls"), read("restoration-costs")
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    offsets = read("stiffness")["offsets_deg"]
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != record[key+"_sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    cases = [dict(limit=p["limit"], variant=label, selected=ids, exceeded=0, aligned_exceeded=0, failures=[])
             for p in plans for label, ids in (("prior", p["attempts"][0]["selected"]), ("revised", p["selected"]))]
    # Post hoc controls restore the center of the remaining failing triplet.
    for p in plans:
        extra = {.25: 9, .21: 3}[p["limit"]]
        cases.append(dict(limit=p["limit"], variant="center_control", selected=sorted([*p["selected"], extra]),
                          exceeded=0, aligned_exceeded=0, failures=[]))
    if holdout:
        cases = [case for case in cases if case["variant"] != "prior"]
    for i in range(1, len(axes)-1):
        group = slice(i-1, i+2)
        ids = (i-1, i, i+1)
        for angle in angles:
            cache = {}
            def replay(web):
                if web not in cache:
                    lanes = mixed_profiles(ids, profiles["source"][group], profiles["decoded"][group], web)
                    cache[web] = samples(lanes, axes[group], angle, offsets, record["travel_mm"],
                                         [record["stiffness_ratios"]])
                return cache[web]
            original = replay(())
            for case in cases:
                hybrid = replay(tuple(j for j in ids if j not in case["selected"]))
                for src, trial in zip(original, hybrid, strict=True):
                    errors = src["offsets_deg"]
                    delta = abs(trial["share"]-src["share"])
                    if delta > case["limit"]:
                        case["exceeded"] += 1
                        case["aligned_exceeded"] += int(not any(errors))
                        case["failures"].append(dict(center=i, degrees=angle, offsets_deg=errors, difference=delta))
                    if "worst" not in case or delta > case["worst"]["difference"]:
                        case["worst"] = dict(center=i, degrees=angle, offsets_deg=errors,
                                             source=src["share"], hybrid=trial["share"], difference=delta)
    return dict(job=record["job"], angles_deg=angles, offsets_deg=offsets,
                comparisons_per_case=(len(axes)-2)*len(angles)*len(offsets)**3, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", action="store_true", help="Replay revised and center-control plans at new angles")
    report = measure(Path("docs/physical_ai"), holdout=parser.parse_args().holdout)
    print(json.dumps(report, indent=2, allow_nan=False))
