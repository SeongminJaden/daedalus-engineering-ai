"""Separate center-load fractions without assuming a majority crossing."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples


def separation(source, decoded):
    """Axes are command, command error and fixed phase triplet."""
    if source.shape != decoded.shape or source.ndim != 3 or not all(source.shape):
        raise ValueError("Expected matching nonempty command, error and phase arrays")
    if not np.isfinite(source).all() or not np.isfinite(decoded).all():
        raise ValueError("Nonfinite load fraction")
    high = source.max(axis=(1, 2))
    low = decoded.min(axis=(1, 2))
    # The phase triplet is fixed while the error can change at every command.
    weakest_peak = float(decoded.min(axis=1).max(axis=0).min())
    return dict(source_maximum=high.tolist(), decoded_minimum=low.tolist(),
                worst_peak_gap=weakest_peak-float(high.max()),
                best_single_index=int(np.argmax(low-high)))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    plan, record, hulls = map(read, ("angle-bias", "stiffness", "roller-hulls"))
    i = plan["center"]
    group = slice(i-1, i+2)
    axes = np.asarray(read("roller-width")["axes_xy_m"])[group]
    commands = plan["selected_deg"]
    result = dict(job=plan["job"], center=i, travel_mm=plan["travel_mm"],
                  stiffness_ratios=plan["stiffness_ratios"], commands_deg=commands)
    for label, errors in (("selection", plan["biases_deg"]), ("validation", plan["held_out_biases_deg"])):
        arrays = []
        for key in ("source", "decoded"):
            if hulls[key]["sha256"] != plan[key]["sha256"]:
                raise ValueError("Mismatched mesh digests")
            result[key+"_sha256"] = hulls[key]["sha256"]
            profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
            cache = {}
            def shares(angle):
                if angle not in cache:
                    rows = samples(profiles, axes, angle, record["offsets_deg"],
                                   plan["travel_mm"], [plan["stiffness_ratios"]])
                    cache[angle] = [r["share"] for r in rows]
                return cache[angle]
            arrays.append(np.array([[shares(round(c+e, 2)) for e in errors] for c in commands]))
        report = separation(*arrays)
        if label == "selection":
            index = report["best_single_index"]
            result["selected_deg"] = commands[index]
        report.pop("best_single_index")
        result[label] = dict(errors_deg=errors, **report,
                             selected_gap=report["decoded_minimum"][index]-report["source_maximum"][index])
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
