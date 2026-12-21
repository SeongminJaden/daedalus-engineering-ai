"""Minimise travel at the certified number of inward magnitudes on job 400."""
from functools import cache
import json

import numpy as np

from scripts.workcell_command_intervals import (
    CONTACT_SHA256, ERROR_UM, RADIUS, ROOT, STEP_UM, cover, evaluate, load, planes, read,
)

PARENT = "865c76aa4c62bb158b3dc08d963bc732bd29bced6eda7f8d1205341c53d5b7fb"


def minimum_travel(intervals):
    """Assign contiguous blocks sorted by lower endpoint to their maximum lower bound."""
    count = len(cover(intervals))
    ordered = sorted(intervals.values())

    @cache
    def solve(i, left):
        if left == 0:
            return (0, ()) if i == len(ordered) else None
        best = None
        ceiling = float("inf")
        for j in range(i, len(ordered) - left + 1):
            lo, hi = ordered[j]
            ceiling = min(ceiling, hi)
            if lo > ceiling:
                break
            tail = solve(j+1, left-1)
            if tail is not None:
                candidate = ((j-i+1)*lo + tail[0], (lo,) + tail[1])
                if best is None or candidate < best:
                    best = candidate
        return best

    return solve(0, count)


def study():
    parent = json.loads(read("workcell-command-intervals-400.json", PARENT))
    if parent["step_um"] != STEP_UM or parent["error_um"] != ERROR_UM or parent["parent_sha256"] != CONTACT_SHA256:
        raise ValueError("Changed alignment conditions")
    archive = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    axes = {c["name"]: np.array(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    layer = load(read("workcell-bushing-collision-v1.glb", archive["collision_sha256"]))
    mesh = next(iter(layer.geometry.values()))
    _, normals, support = planes(mesh)
    intervals = {r["name"]: (r["lower_step"], r["upper_step"]) for r in parent["rows"]}
    cost, commands = minimum_travel(intervals)
    if len(set(commands)) != len(parent["commands"]) or set(intervals) != set(axes):
        raise ValueError("Different command budget or site roster")
    rows = []
    for r in parent["rows"]:
        name = r["name"]
        lo, hi = intervals[name]
        chosen = min(v for v in commands if lo <= v <= hi)
        result = evaluate(mesh, axes[name], normals, support, RADIUS, chosen*STEP_UM)
        if result["contact_mm"] is not None:
            raise ValueError("Limiting direction failed insertion")
        rows.append(dict(name=name, step=chosen, previous_um=r["assigned"]["command_um"], **result))
    if sum(r["step"] for r in rows) != cost:
        raise ValueError("Assignment differs from optimum")
    return dict(schema="daedalus.workcell_command_travel.v1", parent_sha256=PARENT,
                step_um=STEP_UM, error_um=ERROR_UM, command_steps=list(commands),
                total_um=cost*STEP_UM, previous_total_um=sum(r["previous_um"] for r in rows),
                min_slack_um=min(r["slack_um"] for r in rows),
                previous_min_slack_um=min(r["assigned"]["slack_um"] for r in parent["rows"]),
                scope="Offline job 400 axes. Known inward directions and equal site weights.", rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
