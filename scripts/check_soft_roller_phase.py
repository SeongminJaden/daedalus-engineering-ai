"""Vary individual roller angles around four peaks at 1.4 mm reference travel."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.isolate_half_turn import phase_controls
from scripts.validate_restoration_rates import compare


def summarize(reference, trial, limit):
    for a, b in zip(reference, trial, strict=True):
        if a["command_deg"] != b["command_deg"]:
            raise ValueError("Mismatched commands")
    result = compare(reference, trial, limit)
    worst = max(range(len(trial)), key=lambda i: abs(reference[i]["share"]-trial[i]["share"]))
    result["worst"]["command_deg"] = reference[worst]["command_deg"]
    flips = [(a, b) for a, b in zip(reference, trial) if (a["share"] > .5) != (b["share"] > .5)]
    result["majority_gained"] = sum(b["share"] > .5 for a, b in flips)
    result["majority_lost"] = len(flips)-result["majority_gained"]
    result["majority_commands_deg"] = sorted({b["command_deg"] for _, b in flips})
    j = max(range(len(trial)), key=lambda k: trial[k]["share"])
    result["peak_load"] = dict(**trial[j], source=reference[j]["share"])
    result["max_middle_share"] = trial[j]["share"]
    result["max_source_share"] = max(r["share"] for r in reference)
    return result


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("soft-peaks", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    offsets = [-.5, 0., .5]
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        registered = phase_controls(src[1], web)[1]["residual"]
        settings = row["settings"]
        for name, profile, alternate in (("web", web, registered), ("registered", registered, web)):
            anchor = row["reports"][name]["local"]["peak"]
            ref, trial, other = [], [], []
            for j in range(-25, 26):
                degree = anchor["degrees"] + .05*j
                for target, middle, key in ((ref, src[1], "source"), (trial, profile, "trial"),
                                            (other, alternate, None)):
                    rows = samples([src[0], middle, src[2]], axes[group], degree, offsets,
                                   settings["travel_mm"], [settings["stiffness_ratios"]])
                    if j == 0 and key:
                        base, = [r for r in rows if list(r["offsets_deg"]) == settings["offsets_deg"]]
                        if abs(base["share"]-anchor[key]) > 1e-10:
                            raise ValueError("Peak replay mismatch")
                    target.extend(dict(r, command_deg=degree) for r in rows)
            results.append(dict(center=i, variant=name, anchor_deg=anchor["degrees"],
                                alternate=summarize(ref, other, prior["limit"]),
                                both_majority=sum(a["share"] > .5 and b["share"] > .5
                                                  for a, b in zip(trial, other, strict=True)),
                                **summarize(ref, trial, prior["limit"])))
    return dict(job=prior["job"], limit=prior["limit"], offsets_deg=offsets, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
