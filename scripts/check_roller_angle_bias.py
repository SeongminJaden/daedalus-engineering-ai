"""Select commands covering observable phase triplets under fixed angular bias."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.select_platen_phases import select


def plan(hits, steps, biases):
    """Cover every observable case at each bias, allowing different witnessing commands."""
    index = {step: i for i, step in enumerate(steps)}
    commands = [s for s in steps if all(s+b in index for b in biases)]
    rows = []
    for case in np.flatnonzero(hits.any(axis=0)):
        for bias in biases:
            choices = [s for s in commands if hits[index[s+bias], case]]
            rows.append(dict(center=len(rows), full=dict(samples=3600), majority_steps=choices))
    if not rows:
        raise ValueError("No observed majority")
    return [round(r["degrees"]*10) for r in select(rows)]


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    control, record, hulls = map(read, ("stiffness-rescan", "stiffness", "roller-hulls"))
    i = control["center"]
    group = slice(i-1, i+2)
    axes = np.array(read("roller-width")["axes_xy_m"])[group]
    steps = range(1551, 1600)
    biases = range(-2, 3)
    held_out = [-.15, -.05, .05, .15]
    result = dict(held_out_biases_deg=held_out, job=control["job"], center=i, travel_mm=control["travel_mm"],
                  stiffness_ratios=control["stiffness_ratios"], biases_deg=[b/10 for b in biases])
    for key in ("decoded", "source"):
        if hulls[key]["sha256"] != record[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        shares = np.array([[r["share"] for r in samples(profiles, axes, s/10, record["offsets_deg"],
                            control["travel_mm"], [control["stiffness_ratios"]])] for s in steps])
        hits = shares > .5
        if key == "decoded":
            selected = plan(hits, steps, biases)
            result["selected_deg"] = [s/10 for s in selected]
            result["observable_offsets_deg"] = [case for case, hit in zip(
                product(record["offsets_deg"], repeat=3), hits.any(axis=0), strict=True) if hit]

        def check(commands):
            covered = np.array([hits[[steps.index(s+b) for s in commands]].any(axis=0) for b in biases])
            return dict(counts=covered.sum(axis=1).tolist(), common=int(covered.all(axis=0).sum()))

        validation = []
        for bias in held_out:
            angles = [s/10+bias for s in selected]
            trial = np.array([[r["share"] for r in samples(profiles, axes, angle, record["offsets_deg"],
                              control["travel_mm"], [control["stiffness_ratios"]])] for angle in angles])
            validation.append((trial > .5).any(axis=0))
        if not all(np.array_equal(mask, hits.any(axis=0)) for mask in validation):
            raise ValueError("Held-out phase triplets differ from the selection grid")
        result[key] = dict(held_out_counts=np.sum(validation, axis=1).tolist(),
                           held_out_common=int(np.all(validation, axis=0).sum()), sha256=hulls[key]["sha256"], baseline=check([1570, 1575, 1580]),
                           selected=check(selected), peak=float(shares.max()))
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
