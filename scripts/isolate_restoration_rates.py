"""Test extra source profiles at the two load-sensitive placements and their neighbors."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.isolate_roller_reversal import subsets
from scripts.measure_platen_phase import mixed_profiles
from scripts.validate_restoration_rates import compare


def summarize(tables, added, center):
    rows = []
    for i, table in tables.items():
        local = tuple(j for j in added if abs(i-j) <= 1)
        rows.extend(table[local])
    target = [r for r in rows if r["center"] == center]
    return dict(added=added, target_exceeded=sum(r["exceeded"] for r in target),
                target_peak=max(r["difference"] for r in target),
                total_exceeded=sum(r["exceeded"] for r in rows),
                worst=max(rows, key=lambda r: r["difference"]))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    controls, study, hulls = map(read, ("phase-holdout", "restoration-rates", "roller-hulls"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    rates = read("stiffness")
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != rates[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    results = []
    for case in controls["cases"]:
        if case["variant"] != "center_control":
            continue
        center = case["worst"]["center"]
        angle = case["worst"]["degrees"]
        fixed = set(case["selected"])
        options = [i for i in range(center-1, center+2) if i not in fixed]
        trials = [r for r in study["trials"] if r["center"] == center]
        tables = {}
        for i in range(1, len(axes)-1):
            ids = (i-1, i, i+1)
            group = slice(i-1, i+2)
            active = [j for j in options if j in ids]
            if not active:
                continue
            tables[i] = {extra: [] for extra in subsets(active)}
            for trial in trials:
                cache = {}
                def replay(web):
                    if web not in cache:
                        lanes = mixed_profiles(ids, profiles["source"][group], profiles["decoded"][group], web)
                        cache[web] = samples(lanes, axes[group], angle, study["offsets_deg"],
                                             trial["travel_mm"], study["rates"])
                    return cache[web]
                for extra, rows in tables[i].items():
                    web = tuple(j for j in ids if j not in fixed and j not in extra)
                    r = compare(replay(()), replay(web), case["limit"])
                    if i == center and not extra and (r["exceeded"] != trial["exceeded"] or
                            abs(r["worst"]["difference"]-trial["worst"]["difference"]) > 1e-10):
                        raise ValueError("Baseline replay mismatch")
                    rows.append(dict(center=i, travel_mm=trial["travel_mm"], exceeded=r["exceeded"], **r["worst"]))
        # Freeze the single-center intervention and check the most demanding travel.
        validation = []
        travel = min(t["travel_mm"] for t in trials)
        for deg in (angle-2.5, angle+2.5):
            for i in tables:
                ids = (i-1, i, i+1)
                group = slice(i-1, i+2)
                src = profiles["source"][group]
                web = set(ids)-fixed-{center}
                lanes = mixed_profiles(ids, src, profiles["decoded"][group], web)
                ref, trial = [samples(p, axes[group], deg, study["offsets_deg"], travel, study["rates"])
                              for p in (src, lanes)]
                validation.append(dict(center=i, degrees=deg, travel_mm=travel,
                                       **compare(ref, trial, case["limit"])))
        results.append(dict(limit=case["limit"], center=center, degrees=angle, fixed=sorted(fixed),
                            placements=list(tables), validation=validation,
                            pairs_per_placement=sum(t["pairs"] for t in trials),
                            cases=[summarize(tables, extra, center) for extra in subsets(options)]))
    return dict(job=study["job"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
