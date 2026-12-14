"""Resolve each neighbor's effect when the complete triplet changes a majority."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def all_required(trace):
    return trace["111"] > .5 and all(trace[f"{v:03b}"] <= .5 for v in range(7))


def attribution(left, right, final):
    """Which single neighbor reproduces the full change at fixed WEB middle?"""
    a, b = (left > .5) == final, (right > .5) == final
    return "either" if a and b else "left" if a else "right" if b else "both_required"


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-transfer", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    angles = np.arange(prior["samples"])*(360/prior["samples"])
    settings = prior["settings"]
    results, controls = [], []
    for record in prior["results"]:
        i = record["center"]
        group = slice(i-1, i+2)
        a,b,c = map(np.asarray, hulls["source"]["xy_mm"][group])
        x,y,z = map(np.asarray, hulls["decoded"]["xy_mm"][group])
        def run(lanes, commands):
            return curve(lanes, axes[group], commands, settings)
        mid, full = (run(lanes, angles) for lanes in ((a,y,c), (x,y,z)))
        ids = np.flatnonzero((mid > .5) != (full > .5))
        if (np.count_nonzero(full[ids] > .5) != record["neither"] or
                np.count_nonzero(mid[ids] > .5) != record["suppressed_middle"]):
            raise ValueError("Archived majority changes do not match")
        left, right = (run(lanes, angles[ids]) for lanes in ((x,y,c), (a,y,z)))
        rows = []
        for j, l, r in zip(ids, left, right, strict=True):
            hit = bool(full[j] > .5)
            rows.append(dict(degrees=float(angles[j]), change="gained" if hit else "lost",
                             sufficient=attribution(l, r, hit), middle=float(mid[j]),
                             left=float(l), right=float(r), full=float(full[j])))
        for row in rows:
            if row["change"] != "gained" or row["sufficient"] != "both_required":
                continue
            trace = {}
            for v in range(8):
                bits = f"{v:03b}"
                lanes = [profiles[int(bit)] for bit, profiles in zip(bits, ((a,x),(b,y),(c,z)))]
                trace[bits] = float(run(lanes, [row["degrees"]])[0])
            controls.append(dict(center=i, degrees=row["degrees"], shares=trace,
                                 all_required=all_required(trace)))
        results.append(dict(center=i, cases=rows))
    return dict(job=prior["job"], settings=settings, results=results, controls=controls)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
