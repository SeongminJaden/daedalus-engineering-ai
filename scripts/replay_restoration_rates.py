"""Replay the local spring-rate corrections over every conveyor placement."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import mixed_profiles
from scripts.validate_restoration_rates import compare


def placement(i, profiles, axes, study, case, extra=None):
    ids = (i-1, i, i+1)
    group = slice(i-1, i+2)
    src = profiles["source"][group]
    fixed = set(case["fixed"])
    if extra is not None:
        fixed.add(case["center"])
    prior = set(ids)-fixed
    revised = prior-{case["center"] if extra is None else extra}
    original_rows, old_rows, new_rows = [], [], []
    for trial in study["trials"]:
        if trial["center"] != case["center"]:
            continue
        travel = trial["travel_mm"]
        cache = {}
        def replay(web):
            if web not in cache:
                lanes = mixed_profiles(ids, src, profiles["decoded"][group], web)
                cache[web] = samples(lanes, axes[group], case["degrees"], study["offsets_deg"],
                                     travel, study["rates"])
            return cache[web]
        for rows, web in ((original_rows, ()), (old_rows, tuple(sorted(prior))),
                          (new_rows, tuple(sorted(revised)))):
            rows.extend(dict(r, travel_mm=travel) for r in replay(web))
    def summary(rows):
        report = compare(original_rows, rows, case["limit"])
        j = max(range(len(rows)), key=lambda k: abs(original_rows[k]["share"]-rows[k]["share"]))
        report["worst"]["travel_mm"] = rows[j]["travel_mm"]
        return report
    return dict(center=i, prior=summary(old_rows), revised=summary(new_rows))


def summarize(rows, variant):
    failures = [r["center"] for r in rows if r[variant]["exceeded"]]
    peak = max(rows, key=lambda r: r[variant]["worst"]["difference"])
    return dict(failing_centers=failures, exceeded=sum(r[variant]["exceeded"] for r in rows),
                pairs=sum(r[variant]["pairs"] for r in rows),
                worst=dict(center=peak["center"], **peak[variant]["worst"]))


def shifted_plan(profiles, axes, study, case):
    fixed = sorted(set(case["fixed"]) | {6, 11})
    active = [i for i in range(1, len(axes)-1) if not {i-1, i, i+1}.issubset(fixed)]
    results = []
    for change in (-1.25, 1.25, 90., 180.):
        angle = case["degrees"] + change
        frozen = dict(case, fixed=fixed, degrees=angle)
        rows = [placement(i, profiles, axes, study, frozen) for i in active]
        results.append(dict(degrees=angle, **summarize(rows, "revised"),
                            exceeded_by_center=[r["revised"]["exceeded"] for r in rows]))
    return dict(fixed=fixed, active_centers=active, limit=case["limit"], results=results)


def measure(data, isolate=False, shifted=False):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    plans, study, hulls, hashes = map(read, ("rate-subsets", "restoration-rates", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    if shifted:
        case, = [c for c in plans["results"] if c["center"] == 6]
        return dict(job=plans["job"], **shifted_plan(profiles, axes, study, case))
    results = []
    for case in plans["results"]:
        if isolate:
            if case["center"] != 6:
                continue
            for extra in (10, 11):
                rows = [placement(i, profiles, axes, study, case, extra)
                        for i in range(extra-1, extra+2)]
                results.append(dict(added=extra, degrees=case["degrees"], limit=case["limit"],
                                    prior=summarize(rows, "prior"), revised=summarize(rows, "revised")))
            continue
        rows = [placement(i, profiles, axes, study, case) for i in range(1, len(axes)-1)]
        for variant, added in (("prior", []), ("revised", [case["center"]])):
            ref, = [c for c in case["cases"] if c["added"] == added]
            local = summarize([r for r in rows if r["center"] in case["placements"]], variant)
            if local["exceeded"] != ref["total_exceeded"] or abs(
                    local["worst"]["difference"]-ref["worst"]["difference"]) > 1e-10:
                raise ValueError("Local control mismatch")
        results.append(dict(limit=case["limit"], degrees=case["degrees"], added=case["center"],
                            prior=summarize(rows, "prior"), revised=summarize(rows, "revised"),
                            exceeded_by_center=[r["revised"]["exceeded"] for r in rows]))
    return dict(job=plans["job"], results=results)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--shifted", action="store_true", help="Freeze 6 and 11 and change the command")
    mode.add_argument("--isolate", action="store_true", help="Compare rollers 10 and 11 after restoring 6")
    args = parser.parse_args()
    print(json.dumps(measure(Path("docs/physical_ai"), args.isolate, args.shifted), indent=2, allow_nan=False))
