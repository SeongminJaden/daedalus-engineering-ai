"""Check the short job 400 schedule when roller phases differ."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve
from scripts.sample_triplet_commands import cover


def classify(indices, selected, shares):
    if len(indices) != len(shares) or not np.isfinite(shares).all():
        raise ValueError("Expected a finite share for every command")
    available = [i for i, v in zip(indices, shares) if v > .5]
    if selected.intersection(available):
        return "detected", []
    return ("missed", available) if available else ("absent", [])


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("command-cover", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    selected = {int(t*2) for t in prior["stable_cover_deg"]}
    results = []
    constraints = [row["stable_indices"] for row in prior["episodes"]]
    additions = []
    for step in (.1, .5):
        phases = [p for p in product((-step, 0., step), repeat=3) if len(set(p)) > 1]
        counts = dict(detected=0, missed=0, absent=0)
        misses, absent = [], []
        for n, row in enumerate(prior["episodes"]):
            i = row["center"]
            group = slice(i-1, i+2)
            indices = row["indices"]
            angles = np.asarray(indices)/2
            for offsets in phases:
                settings = dict(prior["settings"], offsets_deg=offsets)
                shares = curve(profiles["decoded"][group], axes[group], angles, settings)
                status, alternatives = classify(indices, selected, shares)
                counts[status] += 1
                if status != "absent":
                    eligible = [j for j, v in zip(indices, shares) if v > .5]
                    if any((a+1) % 720 != b for a, b in zip(eligible, eligible[1:])):
                        raise ValueError("Split positive interval")
                    constraints.append(eligible)
                    if alternatives:
                        additions.append(eligible)
                if status == "missed":
                    source = curve(profiles["source"][group], axes[group], angles, settings)
                    misses.append(dict(episode=n, center=i, offsets_deg=offsets,
                                       alternatives_deg=[k/2 for k in alternatives],
                                       peak=float(max(shares)), source_peak=float(max(source))))
                elif status == "absent":
                    absent.append([n, phases.index(offsets)])
        revised = cover(constraints, 720)
        if any(not set(revised).intersection(run) for run in constraints):
            raise ValueError("Uncovered phase case")
        results.append(dict(step_deg=step, phases=phases, counts=counts, misses=misses, absent=absent,
                            cumulative_extra_deg=[i/2 for i in cover(additions, 720)],
                            cumulative_replanned_deg=[i/2 for i in revised]))
    return dict(job=prior["job"], settings=prior["settings"], commands_deg=prior["stable_cover_deg"],
                results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
