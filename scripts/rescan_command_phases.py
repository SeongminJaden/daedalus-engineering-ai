"""Resample the 140 job 400 phase cases without a hit on their original grid."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def rescan(indices, sample):
    """Use unwrapped 0.05 degree ticks so an interval may cross zero."""
    if not indices or any((a+1) % 720 != b for a, b in zip(indices, indices[1:])):
        raise ValueError("Expected consecutive half-degree indices")
    first = indices[0]*10
    last = first + (len(indices)-1)*10
    ticks = np.arange(first-20, last+21)
    degrees = (ticks % 7200)/20
    shares = np.asarray(sample(degrees))
    if shares.shape != degrees.shape or not np.isfinite(shares).all():
        raise ValueError("Expected one finite share per angle")
    hit = shares > .5
    inside = (ticks >= first) & (ticks <= last)
    if any(hit & inside & (ticks % 10 == 0)):
        raise ValueError("Original case had a hit")
    if any(hit & inside):
        status = "interior"
    elif any(hit & (ticks % 10 == 0)):
        status = "adjacent_grid"
    elif any(hit):
        status = "adjacent_fine"
    else:
        status = "no_hit"
    peak = int(shares.argmax())
    return dict(status=status, peak=float(shares[peak]), degrees=float(degrees[peak]),
                inside_peak=float(max(shares[inside])), at_boundary=peak in (0, len(ticks)-1))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, cover, hulls, hashes = map(read, ("command-phases", "command-cover", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    results = []
    for grid in prior["results"]:
        for n, phase in grid["absent"]:
            row = cover["episodes"][n]
            i = row["center"]
            group = slice(i-1, i+2)
            settings = dict(prior["settings"], offsets_deg=grid["phases"][phase])
            def run(key):
                return rescan(row["indices"], lambda angles: curve(profiles[key][group], axes[group], angles, settings))
            src, web = run("source"), run("decoded")
            if web["status"] == "no_hit":
                angles = (web["degrees"] + np.arange(-10, 11)/200) % 360
                for key, record in (("decoded", web), ("source", src)):
                    values = curve(profiles[key][group], axes[group], angles, settings)
                    k = int(values.argmax())
                    record.update(local_peak=float(values[k]), local_deg=float(angles[k]))
            results.append(dict(center=i, episode=n, offsets_deg=settings["offsets_deg"],
                                source=src, web=web))
    return dict(job=prior["job"], settings=prior["settings"], padding_deg=1., step_deg=.05, local_step_deg=.005, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
