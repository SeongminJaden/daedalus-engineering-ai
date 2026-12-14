"""Bracket registered-profile majority transitions around integer commands."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.refine_roller_sectors import bracket
from scripts.sweep_half_turn import curve, phase_controls


def boundaries(share, command):
    if share(command) <= .5:
        raise ValueError("Expected a majority at the anchor")
    edges = []
    for sign in (-1, 1):
        inside = command
        for j in range(1, 201):
            outside = command + sign*j*.005
            if share(outside) <= .5:
                lo, hi = sorted((inside, outside))
                edge = bracket(share, lo, hi, .5, sign < 0)
                edges.append(dict(lo_deg=edge["lo_deg"], hi_deg=edge["hi_deg"],
                                  lo_share=edge["lo_error"], hi_share=edge["hi_error"]))
                break
            inside = outside
        else:
            raise ValueError("No transition within one degree")
    entry, end = edges
    width = (end["lo_deg"]+end["hi_deg"]-entry["lo_deg"]-entry["hi_deg"])/2
    return dict(entry=entry, exit=end, width_deg=width)


def distinct_poses(cases):
    return len({(c["center"], tuple(c["command_deg"] + angle for angle in c["offsets_deg"]))
                for c in cases})


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("integer-phase", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    cases = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = [src[0], phase_controls(src[1], web)[1]["residual"], src[2]]
        for grid in row["groups"]:
            count = 0
            for command in grid["registered"]["majority_commands_deg"]:
                trials = samples(registered, axes[group], command, prior["offsets_deg"],
                                 row["travel_mm"], [row["stiffness_ratios"]])
                for trial in trials:
                    if trial["share"] <= .5:
                        continue
                    witness = dict(trial, travel_mm=row["travel_mm"])
                    def share(deg):
                        return float(curve(registered, axes[group], [deg], witness)[0])
                    if abs(share(command)-trial["share"]) > 1e-10:
                        raise ValueError("Anchor replay mismatch")
                    original = float(curve(src, axes[group], [command], witness)[0])
                    if original > .5:
                        raise ValueError("Unexpected source majority")
                    cases.append(dict(center=i, command_deg=command, source=original,
                                      **witness, **boundaries(share, command)))
                    count += 1
            if count != grid["registered"]["majority_gained"]:
                raise ValueError("Majority count mismatch")
    return dict(job=prior["job"], distinct_poses=distinct_poses(cases), cases=cases)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
