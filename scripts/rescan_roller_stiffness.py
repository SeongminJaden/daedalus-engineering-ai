"""Can a second angle restore a center majority under unequal support stiffness?"""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples


def coverage(shares, baseline):
    """Rows are angles, columns are fixed phase triplets."""
    missed = shares[baseline] <= .5
    trial = shares[:, missed]
    if not trial.size:
        raise ValueError("No missed cases to rescan")
    recovered = (trial > .5).sum(axis=1)
    best = max(range(len(shares)), key=lambda i: (recovered[i], trial[i].min()))
    return dict(missed=int(missed.sum()), best_step=best, recovered=int(recovered[best]),
                recovered_anywhere=int((trial.max(axis=0) > .5).sum()),
                lowest_individual_peak=float(trial.max(axis=0).min()),
                highest_individual_peak=float(trial.max(axis=0).max()))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    record, hulls = read("stiffness"), read("roller-hulls")
    trial = record["decoded"]["trials"][-1]
    rate, = [r for r, n in zip(record["rates"], trial["misses_by_rate"], strict=True) if n]
    center = record["center"]
    group = slice(center-1, center+2)
    axes = np.asarray(read("roller-width")["axes_xy_m"])[group]
    angles = np.arange(144)*2.5
    baseline, = np.flatnonzero(angles == record["degrees"])

    def replay(key, angle):
        if record[key]["sha256"] != hulls[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        rows = samples(profiles, axes, angle, record["offsets_deg"], trial["travel_mm"], [rate])
        return np.array([row["share"] for row in rows])

    shares = np.array([replay("decoded", angle) for angle in angles])
    report = coverage(shares, baseline)
    if report["missed"] != trial["cases"]-trial["majority"]:
        raise ValueError("Unexpected baseline miss count")
    best = report["best_step"]
    missed = shares[baseline] <= .5
    source = replay("source", angles[best])
    fine_angles = (angles[best]+np.arange(-24, 25)*.1) % 360
    fine = np.array([replay("decoded", angle) for angle in fine_angles])[:, missed]
    fine_baseline = len(fine_angles)//2
    refined = coverage(fine, fine_baseline)
    best_fine = fine_angles[refined["best_step"]]
    refined["best_deg"] = float(best_fine)
    refined["source_maximum"] = float(replay("source", best_fine)[missed].max())
    cases = np.array(list(product(record["offsets_deg"], repeat=3)))[missed]
    refined["crossings"] = [dict(offsets_deg=case.tolist(), angles_deg=fine_angles[col > .5].tolist())
                            for case, col in zip(cases, fine.T, strict=True) if col.max() > .5]
    refined["start_deg"] = float(fine_angles[0])
    refined["end_deg"] = float(fine_angles[-1])
    refined["step_deg"] = .1
    return dict(job=record["job"], center=center, travel_mm=trial["travel_mm"], stiffness_ratios=rate,
                baseline_deg=record["degrees"], grid_step_deg=2.5, samples=len(angles), **report,
                best_deg=float(angles[best]), source_maximum=float(source[missed].max()),
                decoded_minimum=float(shares[best, missed].min()),
                refined=refined,
                missed_offsets_deg=cases.tolist())


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
