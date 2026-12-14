"""Separate vertical and lateral changes at the job 400 center 3 contacts."""
import json
from pathlib import Path

import numpy as np

from scripts.check_triplet_crowns import solve
from scripts.check_triplet_crossing import screen
from scripts.measure_platen_compliance import reactions


def align(lanes, contacts, target, axes):
    """Translate whole profiles to align specified active-contact coordinates."""
    delta = (np.asarray(target) - np.asarray(contacts)) * axes
    return [lane + shift for lane, shift in zip(lanes, delta, strict=True)]


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-crowns", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    center = prior["center"]
    group = slice(center - 1, center + 2)
    rates = prior["settings"]["stiffness_ratios"]
    travel = prior["settings"]["travel_mm"]
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    def rotated(key, degrees):
        angle = np.deg2rad(degrees)
        c, s = np.cos(angle), np.sin(angle)
        return [np.asarray(p) @ [[c, s], [-s, c]] + 1000 * (axis - axes[center])
                for p, axis in zip(hulls[key]["xy_mm"][group], axes[group], strict=True)]

    def experiment(degrees):
        lanes = rotated("decoded", degrees)
        web = solve(lanes, rates, travel)
        src = solve(rotated("source", degrees), rates, travel)
        row = dict(degrees=degrees, source=src["shares"][1])
        for name, mask in (("web", (0, 0)), ("height_only", (1, 0)),
                           ("lateral_only", (0, 1)), ("aligned", (1, 1))):
            profiles = align(lanes, web["xy_mm"], src["xy_mm"], mask)
            report = solve(profiles, rates, travel)
            check = reactions(profiles, travel, stiffness_ratios=rates)
            if not np.allclose(check["shares"], report["shares"], atol=1e-10, rtol=0):
                raise ValueError("Equilibrium disagreement")
            row[name] = dict(middle=report["shares"][1], indices=report["indices"],
                             min_gap_mm=min(report["runner_up_gap_mm"]))
        if abs(row["web"]["middle"] - web["shares"][1]) > 1e-10:
            raise ValueError("Unmatched WEB reference")
        return row

    cache = {}

    def sample(angles, name):
        values = []
        for t in angles:
            if t not in cache:
                cache[t] = experiment(float(t))
            values.append(cache[t][name]["middle"])
        return np.asarray(values)

    names = ("web", "height_only", "lateral_only", "aligned")
    grids = {name: screen(lambda angles: sample(angles, name)) for name in names}
    results = []
    for anchor in prior["results"]["decoded"]:
        row = experiment(anchor["degrees"])
        if abs(row["web"]["middle"] - anchor["shares"][1]) > 1e-10:
            raise ValueError("Archived share changed")
        results.append(row)
    disagreements = [row for t, row in sorted(cache.items())
                     if (row["web"]["middle"] > .5) != (row["height_only"]["middle"] > .5)
                     and t in np.linspace(175., 175.5, 51)]
    for row in cache.values():
        if abs(row["aligned"]["middle"] - row["source"]) > 1e-10:
            raise ValueError("Alignment did not restore source share")
        if any(row[n]["indices"] != row["web"]["indices"] for n in names):
            raise ValueError("Active contact changed")
    return dict(job=prior["job"], center=center, settings=prior["settings"], grids=grids, grid_disagreements=disagreements, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
