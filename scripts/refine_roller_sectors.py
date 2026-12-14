"""Refine sampled transitions in the job 400 static load-share map."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import controls, curve, phase_controls


def bracket(error, lo, hi, limit, entering):
    left, right = error(lo), error(hi)
    if (left > limit) == entering or (right > limit) != entering:
        raise ValueError("Archived transition does not bracket the requested limit")
    for _ in range(14):
        mid = (lo+hi)/2
        value = error(mid)
        if (value > limit) == entering:
            hi, right = mid, value
        else:
            lo, left = mid, value
    return dict(lo_deg=lo, hi_deg=hi, lo_error=left, hi_error=right)


def refine(report, error, limit):
    step = 360/report["samples"]
    rows = []
    for run in report["runs"]:
        start = run["first_deg"]
        end = start + (run["samples"]-1)*step
        entry = bracket(error, start-step, start, limit, True)
        exit_edge = bracket(error, end, end+step, limit, False)
        rows.append(dict(entry=entry, exit=exit_edge,
                         width_deg=(exit_edge["hi_deg"]+exit_edge["lo_deg"]-entry["hi_deg"]-entry["lo_deg"])/2))
    return dict(sectors=rows, total_deg=sum(r["width_deg"] for r in rows))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("full-turn", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        reports = {}
        for name, middle in (("web", web), ("center_scale", controls(src[1], web)[1]["residual"]),
                             ("registered", phase_controls(src[1], web)[1]["residual"])):
            def error(angle):
                def share(profile):
                    return curve([src[0], profile, src[2]], axes[group], [angle], row["witness"])[0]
                return float(abs(share(middle)-share(src[1])))
            reports[name] = refine(row["reports"][name][-1], error, prior["limit"])
        results.append(dict(center=i, rotation_deg=row["rotation_deg"], reports=reports))
    return dict(job=prior["job"], limit=prior["limit"], results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
