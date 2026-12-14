"""Test independent roller phase errors at job 400 three-profile witnesses."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.isolate_triplet_sides import all_required
from scripts.sweep_half_turn import curve


def summarize(traces):
    """Separate loss of the majority from loss of three-profile dependence."""
    retained = [offset for offset, shares in traces.items() if all_required(shares)]
    lost = [offset for offset, shares in traces.items() if shares["111"] <= .5]
    partial = len(traces) - len(retained) - len(lost)
    worst = min(traces, key=lambda offset: traces[offset]["111"])
    return dict(required=len(retained), partial_suffices=partial, lost=len(lost),
                min_full=traces[worst]["111"], min_at_deg=worst,
                max_full=max(row["111"] for row in traces.values()))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-sides", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    results = []
    for case in prior["controls"]:
        i, angle = case["center"], case["degrees"]
        group = slice(i - 1, i + 2)
        profiles = {bit: list(map(np.asarray, hulls[key]["xy_mm"][group]))
                    for bit, key in enumerate(("source", "decoded"))}
        variants = {f"{n:03b}": [profiles[int(bit)][j] for j, bit in enumerate(f"{n:03b}")]
                    for n in range(8)}

        def evaluate(offset):
            settings = dict(prior["settings"], offsets_deg=offset)
            return {bits: float(curve(lanes, axes[group], [angle], settings)[0])
                    for bits, lanes in variants.items()}

        baseline = evaluate((0, 0, 0))
        if not all_required(baseline) or any(abs(v - case["shares"][k]) > 1e-10
                                             for k, v in baseline.items()):
            raise ValueError("Synchronized case mismatch")
        rows = []
        for step in (.1, .5):
            traces = {off: evaluate(off) for off in product((-step, 0, step), repeat=3) if any(off)}
            rows.append(dict(step_deg=step, **summarize(traces)))
        results.append(dict(center=i, degrees=angle, synchronized=baseline["111"], grids=rows))
    return dict(job=prior["job"], settings=prior["settings"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
