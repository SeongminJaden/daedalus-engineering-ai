"""Distinguish repeatable bias from independent errors on local command sets."""
import json
from math import prod
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def summarize(traces):
    """Each row is one command, with symmetric ordered errors across columns."""
    if (traces.ndim != 2 or not traces.shape[0] or traces.shape[1] % 2 != 1
            or not np.isfinite(traces).all()):
        raise ValueError("Expected a finite command by error grid of odd width")
    radius = traces.shape[1] // 2
    misses = traces <= .5
    failures = [np.flatnonzero(row) - radius for row in misses]
    total = traces.shape[1] ** len(traces)
    lost = prod(map(len, failures))
    report = dict(samples=total, missed=lost, common_missed=int(misses.all(axis=0).sum()),
                  misses_by_command=list(map(len, failures)), guaranteed_steps=radius)
    if lost:
        witness = [int(min(values, key=abs)) for values in failures]
        report.update(guaranteed_steps=max(map(abs, witness))-1,
                      first_miss_steps=witness,
                      first_miss_shares=[float(row[radius+err]) for row, err in zip(traces, witness)])
    return report


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("singleton-commands", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    results = []
    radius = prior["radius_steps"]
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        settings = dict(prior["settings"], offsets_deg=row["offsets_deg"])
        shifts = [0, *row["added_steps"]]
        ticks = np.array(shifts)[:, None] + np.arange(-radius, radius+1)
        unique, inverse = np.unique(ticks.ravel(), return_inverse=True)
        angles = row["original_deg"] + unique*prior["step_deg"]
        source, web = [curve(profiles[k][group], axes[group], angles, settings)
                       for k in ("source", "decoded")]
        traces = web[inverse].reshape(ticks.shape)
        if max(source) > .5 or abs(traces.max(axis=0).min()-row["weakest_share"]) > 1e-10:
            raise ValueError("Paired bias replay failed")
        results.append(dict(center=i, episode=row["episode"], offsets_deg=row["offsets_deg"],
                            original_deg=row["original_deg"], shifts_steps=shifts,
                            source_peak=float(max(source)), **summarize(traces)))
    return dict(job=prior["job"], settings=prior["settings"], step_deg=prior["step_deg"],
                radius_steps=radius, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
