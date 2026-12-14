"""Count coverage under a separate shared angular error at each command."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples


def distribution(hits):
    """Count distinct observed triplets, preserving correlations within each command."""
    if hits.ndim != 3 or min(hits.shape) == 0:
        raise ValueError("Expected nonempty command, error and triplet axes")
    states = Counter({0: 1})
    for command in hits:
        outcomes = Counter(sum(1 << int(i) for i in np.flatnonzero(row)) for row in command)
        updated = Counter()
        for seen, count in states.items():
            for mask, repeats in outcomes.items():
                updated[seen | mask] += count*repeats
        states = updated
    histogram = [0]*(hits.shape[2]+1)
    for mask, count in states.items():
        histogram[mask.bit_count()] += count
    return dict(sequences=sum(histogram), counts=histogram[:max(s.bit_count() for s in states)+1],
                guaranteed_triplets=int(hits.all(axis=1).any(axis=0).sum()),
                fixed_error_counts=hits.any(axis=0).sum(axis=1).tolist())


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    control, record, hulls = map(read, ("angle-bias", "stiffness", "roller-hulls"))
    i = control["center"]
    group = slice(i-1, i+2)
    axes = np.asarray(read("roller-width")["axes_xy_m"])[group]
    errors = control["biases_deg"]
    commands = control["selected_deg"]
    result = dict(job=control["job"], center=i, travel_mm=control["travel_mm"],
                  stiffness_ratios=control["stiffness_ratios"], commands_deg=commands, errors_deg=errors)
    for key in ("decoded", "source"):
        if hulls[key]["sha256"] != control[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        hits = np.array([[[row["share"] > .5 for row in samples(
            profiles, axes, round(angle+error, 1), record["offsets_deg"], control["travel_mm"],
            [control["stiffness_ratios"]])] for error in errors] for angle in commands])
        summary = distribution(hits)
        if summary["counts"][0]:
            summary["zero_hit_errors_deg"] = [errors[int(np.flatnonzero(~command.any(axis=1))[0])]
                                              for command in hits]
        if summary["fixed_error_counts"] != control[key]["selected"]["counts"]:
            raise ValueError("Fixed bias replay mismatch")
        cases = product(record["offsets_deg"], repeat=3)
        observable = hits.any(axis=(0, 1))
        counts = hits.sum(axis=1).T
        summary["hits_per_command"] = [dict(offsets_deg=case, counts=row.tolist())
            for case, row, seen in zip(cases, counts, observable, strict=True) if seen]
        result[key] = dict(sha256=control[key]["sha256"], **summary)
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
