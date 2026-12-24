"""Compare twelve design, command and duration options from a pinned synthetic servo report."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from .embodiment_pilot import _digest

PARENT_SHA = "f8c1f0a091d4143b0c612d739faf48193d95e23fbac4e4d66a39cd1bb3968c52"
DEMAND = ("peak_applied_nm", "peak_root_stress_pa", "peak_tip_displacement_m")


def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError("Duration report hash mismatch")
    return json.loads(raw)


def assess(run, tolerance_m, min_passes, caps):
    goals = []
    for row in run["deadlines"]:
        obs = row["achieved"]
        error = obs["goal_error_m"] if obs is not None else None
        goals.append({k:v for k,v in row.items() if k!="achieved"} |
                     dict(error_m=error, within_tracking_limit=None if error is None else error<=tolerance_m))
    if (len(goals)!=5 or goals[0]["time_s"]!=0 or goals[-1]["status"]!="source_rejected"
            or goals[-1]["error_m"] is not None):
        raise ValueError("Unexpected deadline and control roster")
    initial, timed, control = goals[0], goals[1:4], goals[4]
    observed = [g for g in timed if g["error_m"] is not None]
    count = sum(g["within_tracking_limit"] for g in observed)
    metrics = {k:run[k] for k in DEMAND}
    checks = {k:None if metrics[k] is None else metrics[k]<=v for k,v in zip(DEMAND,caps,strict=True)}
    checks["timed_pass_count"] = count>=min_passes if len(observed)==3 else None
    checks["no_clipping"] = run["clipped_commands"]==0 if run["issued_commands"] else None
    complete = len(observed)==3 and all(v is not None for v in checks.values())
    return dict(initial=initial, timed=timed, rejected_control=control, timed_passes=count,
                timed_assessed=len(observed), required_timed_goals=3, scheduled_duration_s=timed[-1]["time_s"],
                terminal_error_m=timed[-1]["error_m"], issued_commands=run["issued_commands"],
                clipped_commands=run["clipped_commands"], termination=run["termination"], **metrics, checks=checks,
                status="unassessed" if not complete else "pass" if all(checks.values()) else "fail")


def frontier(options):
    def objectives(o):
        return (o["scheduled_duration_s"], -o["timed_passes"], o["terminal_error_m"], *(o[k] for k in DEMAND))
    candidates = [(o["option_id"], objectives(o)) for o in options if o["status"]=="pass"]
    return [name for name, x in candidates if not any(y!=x and all(a<=b for a,b in zip(y,x))
                                                       for _,y in candidates)]


def screen(path, *, max_goal_error_m, min_timed_passes, max_torque_nm, max_stress_pa, max_deflection_m):
    caps = (max_torque_nm, max_stress_pa, max_deflection_m)
    if any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in (max_goal_error_m,*caps)):
        raise ValueError("Supply finite nonnegative error and demand ceilings")
    if type(min_timed_passes)!=int or not 0<=min_timed_passes<=3:
        raise ValueError("Minimum timed passes must be an integer from zero to three")
    parent = load(path)
    options = []
    for case in parent["cases"]:
        for mode in ("copied","ik"):
            for duration in ("original","doubled"):
                run = case[mode][duration]
                result = assess(run,max_goal_error_m,min_timed_passes,caps)
                options.append(dict(option_id="/".join((case["design"],mode,duration)),design_sha256=case["design_sha256"],
                                    parent_run_sha256=_digest(run), **result))
    return dict(schema="daedalus.joint_demo_duration_decision.v1", parent_sha256=PARENT_SHA,
                lineage=parent["source_lineage"], duration_task_sha256=parent["task_sha256"],
                matched_start_sha256=parent["source_sha256"], static_commands_sha256=parent["static_sha256"],
                protocol=parent["protocol"], limits=dict(max_goal_error_m=max_goal_error_m,
                min_timed_passes=min_timed_passes,max_torque_nm=max_torque_nm,max_stress_pa=max_stress_pa,
                max_deflection_m=max_deflection_m), options=options, nondominated=frontier(options),
                hardware_feasibility="unassessed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--min-timed-passes",type=int,required=True)
    for arg in ("max-goal-error-m","max-torque-nm","max-stress-pa","max-deflection-m"):
        parser.add_argument("--"+arg,type=float,required=True)
    print(json.dumps(screen(**vars(parser.parse_args())),sort_keys=True,indent=2,allow_nan=False))
