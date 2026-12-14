"""Which shared profile substitutions reproduce the center 16–18 load reversal?"""
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import mixed_profiles


def subsets(ids):
    for n in range(len(ids)+1):
        yield from combinations(ids, n)


def compare(local, ids):
    """Use one consistent mesh choice per roller across overlapping placements."""
    def assemble(chosen):
        return np.array([table[tuple(i for i in chosen if i in window)]
                         for window, table in local.items()])

    source, web = assemble(()), assemble(ids)
    delta = web-source
    if np.any(delta == 0):
        raise ValueError("Expected nonzero paired changes")
    rows = []
    for chosen in subsets(ids):
        hybrid = assemble(chosen)
        signed = (hybrid-source)*np.sign(delta)
        rows.append(dict(web_ids=chosen, signed_minimum_by_center=signed.min(axis=1).tolist(),
                         matching_signs=int((signed > 0).sum()),
                         worst_source_difference=float(np.abs(hybrid-source).max()),
                         worst_share_error=float(np.abs(web-hybrid).max())))
    return rows


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    study, hulls = read("transfer"), read("roller-hulls")
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != study[key+"_sha256"]:
            raise ValueError("Mismatched mesh digests")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    local = {}
    ids = tuple(range(15, 20))
    for center in ids[1:-1]:
        window = (center-1, center, center+1)
        group = slice(center-1, center+2)
        table = local[window] = {}
        for chosen in subsets(window):
            lanes = mixed_profiles(window, profiles["source"][group], profiles["decoded"][group], chosen)
            table[chosen] = np.array([row["share"] for error in study["errors_deg"] for row in
                samples(lanes, axes[group], round(study["degrees"]+error, 2), study["offsets_deg"],
                        study["travel_mm"], [study["stiffness_ratios"]])])
        delta = table[window]-table[()]
        ref, = [r for r in study["placements"] if r["center"] == center]
        if len(delta) != ref["pairs"] or not np.allclose(
                [delta.min(), delta.max()], ref["paired_delta_range"], atol=1e-12, rtol=0):
            raise ValueError("Paired replay mismatch")
    return dict(job=study["job"], degrees=study["degrees"], centers=ids[1:-1],
                pairs_per_center=len(delta), assignments=compare(local, ids))


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
