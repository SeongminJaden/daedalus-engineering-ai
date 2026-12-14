"""Measure command tolerance around isolated job 400 WEB threshold crossings."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def local_window(angles, shares):
    """Return the sampled majority run containing the middle command."""
    if (len(angles) < 3 or len(angles) % 2 == 0 or shares.shape != angles.shape
            or not np.isfinite(shares).all() or not np.isfinite(angles).all()
            or not np.all(np.diff(angles) > 0)):
        raise ValueError("Expected ordered angles and paired finite load shares")
    mid = len(angles)//2
    if shares[mid] <= .5:
        raise ValueError("Expected a central majority")
    left = np.flatnonzero(shares[:mid] <= .5)
    right = np.flatnonzero(shares[mid:] <= .5)
    if not len(left) or not len(right):
        raise ValueError("Increase the search window")
    a, b = int(left[-1]+1), int(mid+right[0]-1)
    return dict(first_deg=float(angles[a]), last_deg=float(angles[b]),
                original_steps=min(mid-a, b-mid), centered_steps=(b-a)//2,
                centered_deg=float(angles[(a+b)//2]), samples=b-a+1)


def guard_commands(shares, radius=25, spacing=20):
    """Test common command errors on a millidegree grid, retaining the original."""
    mid = len(shares)//2
    if mid < radius + spacing or len(shares) != 2*mid+1 or min(radius, spacing) < 1:
        raise ValueError("Insufficient or invalid command grid")
    errors = np.arange(-radius, radius+1)
    for shifts in ((0,), (0, -spacing), (0, spacing), (0, -spacing, spacing)):
        best = np.maximum.reduce([shares[mid + shift + errors] for shift in shifts])
        if min(best) > .5:
            return dict(added_steps=list(shifts[1:]), weakest_share=float(min(best)))
    raise ValueError("Guards leave at least one missed command")


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("phase-extension", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    results = []
    for row in prior["results"]:
        if len(row["eligible_deg"]) != 1:
            continue
        i = row["center"]
        group = slice(i-1, i+2)
        angles = (round(row["witness_deg"]*1000) + np.arange(-50, 51))/1000
        settings = dict(prior["settings"], offsets_deg=row["offsets_deg"])
        source, web = [curve(profiles[key][group], axes[group], angles, settings)
                       for key in ("source", "decoded")]
        if abs(web[50] - row["middle"]) > 1e-10 or max(source) > .5:
            raise ValueError("Reference check failed")
        results.append(dict(episode=row["episode"], center=i, offsets_deg=row["offsets_deg"],
                            original_deg=row["witness_deg"], source_peak=float(max(source)),
                            web_peak=float(max(web)), **local_window(angles, web), **guard_commands(web)))
    return dict(job=prior["job"], settings=prior["settings"], step_deg=.001, radius_steps=25, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
