"""Maximise minimum clearance before minimising travel on archived job 400 axes."""
from bisect import bisect_left, bisect_right
import json

import numpy as np

from scripts import workcell_command_travel as travel
from scripts.workcell_position_disk import margin

PARENT = "8960092e9876f9897b56e2ceda77ef097ffd02a6c3fca80d9873ee368edd7273"


def optimize(intervals, slack):
    """A shared command can move to its group's smallest upper bound without losing slack."""
    budget = len(travel.cover(intervals))
    caps = {hi for lo, hi in intervals.values()}
    candidates = sorted({slack(name, step) for name, (lo, hi) in intervals.items()
                         for step in caps if lo <= step <= hi})

    def restrict(threshold, strict=False):
        result = {}
        for name, (lo, hi) in intervals.items():
            search = bisect_right if strict else bisect_left
            first = lo + search(range(lo, hi+1), threshold, key=lambda step: slack(name, step))
            result[name] = first, hi
        return result

    def feasible(ranges):
        return all(lo <= hi for lo, hi in ranges.values()) and len(travel.cover(ranges)) <= budget

    end = bisect_left(candidates, True, key=lambda x: not feasible(restrict(x)))
    optimum = candidates[end-1]
    allowed = restrict(optimum)
    above = restrict(optimum, strict=True)
    if not feasible(allowed) or feasible(above):
        raise ValueError("Uncertified minimum slack")
    return optimum, allowed, above


def study():
    previous = json.loads(travel.read("workcell-command-travel-400.json", PARENT))
    parent = json.loads(travel.read("workcell-command-intervals-400.json", previous["parent_sha256"]))
    archive = json.loads(travel.read("workcell-bore-contacts-v1.json", parent["parent_sha256"]))
    intervals = {r["name"]: (r["lower_step"], r["upper_step"]) for r in parent["rows"]}
    axes = {c["name"]: np.array(c["offset_xz_m"]) for c in archive["cases"] if c["axis"] == "visual"}
    mesh = next(iter(travel.load(travel.read("workcell-bushing-collision-v1.glb", archive["collision_sha256"])).geometry.values()))
    _, normals, support = travel.planes(mesh)

    def slack(name, step):
        offset = axes[name]
        point = offset * (1 - step * travel.STEP_UM * 1e-6 / np.linalg.norm(offset))
        return margin(point, normals, support, travel.RADIUS)[0] - travel.ERROR_UM

    optimum, allowed, above = optimize(intervals, slack)
    cost, commands = travel.minimum_travel(allowed)
    rows = []
    for name, (lo, hi) in allowed.items():
        step = min(c for c in commands if lo <= c <= hi)
        result = travel.evaluate(mesh, axes[name], normals, support, travel.RADIUS, step * travel.STEP_UM)
        if result["contact_mm"] is not None or result["slack_um"] < optimum:
            raise ValueError("Failed insertion or clearance threshold")
        rows.append(dict(name=name, step=step, lower_step=lo, upper_step=hi,
                         strict_lower_step=above[name][0], **result))
    empty = [name for name, (lo, hi) in above.items() if lo > hi]
    return dict(schema="daedalus.workcell_command_slack.v1", parent_sha256=PARENT,
                command_steps=list(commands), step_um=travel.STEP_UM, error_um=travel.ERROR_UM,
                total_um=cost*travel.STEP_UM, min_slack_um=optimum, strict_empty=empty,
                strict_disjoint_sites=[] if empty else [name for name, _ in travel.cover(above)],
                scope="Offline job 400 visual axes. Inward radial motion only. Equal weights.", rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
