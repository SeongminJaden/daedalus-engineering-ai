"""Test whether the two-profile correction transfers around a full roller turn."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.isolate_roller_reversal import subsets
from scripts.measure_platen_phase import mixed_profiles


def assess(local, ids, angles, restored, replay=()):
    def changes(replaced):
        return np.array([np.abs(table[tuple(i for i in window if i not in replaced)]-table[()])
                         for window, table in local.items()])

    def worst(error):
        i, j = np.unravel_index(error.argmax(), error.shape)
        return dict(center=list(local)[i][1], degrees=float(angles[j]), difference=float(error[i, j]))

    original, corrected = changes(()), changes(restored)
    by_budget = []
    for n in range(len(ids)+1):
        candidates = [(float(changes(group).max()), group) for group in subsets(ids) if len(group) == n]
        peak, group = min(candidates)
        by_budget.append(dict(restored=group, worst_difference=peak))
    transferred = [dict(restored=r["restored"], worst_difference=float(changes(r["restored"]).max()))
                   for r in replay]
    delta = corrected-original
    return dict(pairs=delta.size, baseline=worst(original), corrected=worst(corrected),
                improved=int((delta < -1e-12).sum()), worsened=int((delta > 1e-12).sum()),
                largest_increase=worst(delta) if delta.max() > 1e-12 else None,
                minimum_worst_by_budget=by_budget, grid_choices_replayed=transferred)


def center_effect(window, table, restored):
    kept = tuple(i for i in window if i not in restored)
    before = np.abs(table[window]-table[()])
    after = np.abs(table[kept]-table[()])
    return dict(center=window[1], baseline_max=float(before.max()), corrected_max=float(after.max()),
                improved=int((before-after > 1e-12).sum()), worsened=int((after-before > 1e-12).sum()))


def profile_tables(data, ids):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    study, hulls = read("transfer"), read("roller-hulls")
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != study[key+"_sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    angles = np.arange(288)*1.25
    local = {}
    for center in ids[1:-1]:
        window = (center-1, center, center+1)
        group = slice(center-1, center+2)
        table = local[window] = {}
        for chosen in subsets(window):
            lanes = mixed_profiles(window, profiles["source"][group], profiles["decoded"][group], chosen)
            table[chosen] = np.array([samples(lanes, axes[group], angle, [0.], study["travel_mm"],
                                      [study["stiffness_ratios"]])[0]["share"] for angle in angles])
    return study, angles, local


def measure(data, *, include_neighbors=False):
    if include_neighbors:
        ids, restored = tuple(range(14, 21)), (16, 17, 18)
    else:
        ids, restored = tuple(range(15, 20)), (16, 18)
    study, angles, local = profile_tables(data, ids)
    result = dict(job=study["job"], restored=restored, centers=ids[1:-1], travel_mm=study["travel_mm"],
                  stiffness_ratios=study["stiffness_ratios"], step_deg=2.5)
    for name, start in (("grid", 0), ("midpoints", 1)):
        subset = {w: {k: v[start::2] for k, v in t.items()} for w, t in local.items()}
        replay = result["grid"]["minimum_worst_by_budget"] if start else ()
        result[name] = assess(subset, ids, angles[start::2], restored, replay)
        if include_neighbors:
            result[name]["by_center"] = [center_effect(w, t, restored) for w, t in subset.items()]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-neighbors", action="store_true",
                        help="Check the selected three profiles at every placement they affect")
    args = parser.parse_args()
    report = measure(Path("docs/physical_ai"), include_neighbors=args.include_neighbors)
    print(json.dumps(report, indent=2, allow_nan=False))
