"""Compare archived quarter-second tracking to a half-second replay of identical joint endpoints."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_design_support_tracking as parent

SOURCE_SHA = "84cb4d4a0d662a816f9254d552491feee419c544ee74157840b364916e9755c1"
REQUIRED_GOALS = ((.497,.147,.004),(.505,.154,-.006))
servo = parent.beam.tracking.servo


def replay(arm, seed, end, goal, updates):
    if updates not in (8,16):
        raise ValueError("Expected registered duration")
    q0, q1 = np.array(seed), np.array(end)
    q, v = q0.copy(), np.zeros_like(q0)
    trace = []
    stop = None
    clipped = 0
    for i in range(updates+1):
        ref, speed, acc = parent.beam.tracking.prior.state(q0,q1,i/updates,updates/32)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(time_s=i/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),command=None,
                   reference_q_rad=ref.tolist(),reference_qd_rad_s=speed.tolist(),
                   reference_qdd_rad_s2=acc.tolist(),task_error_m=error)
        trace.append(row)
        if i == updates:
            break
        requested = servo.requested_torque(arm,q,v,acc+servo.KP*(ref-q)+servo.KD*(speed-v))
        if not np.isfinite(requested).all():
            stop = dict(tick=i,substep=0,reason="nonfinite_command")
            break
        applied = np.clip(requested,-parent.CAP_NM,parent.CAP_NM)
        saturated = np.flatnonzero(requested!=applied).tolist()
        clipped += bool(saturated)
        row["command"] = dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=saturated)
        for substep in range(1,9):
            q,v = servo.midpoint_step(arm,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=i,substep=substep,reason="nonfinite_or_joint_travel")
                break
        if stop:
            break
    return dict(cap_nm=parent.CAP_NM,stop=stop,completed=stop is None,trace=trace,clipped_commands=clipped,
                terminal_task_error_m=error if stop is None else None,goal_pass=error<=.001 if stop is None else None)


def select(rows, field):
    result = []
    for name in ("short","nominal","long"):
        for method in ("baseline","adapted"):
            selected = [r for r in rows if r["design"]==name and r["method"]==method
                        and tuple(r["goal_m"]) in REQUIRED_GOALS]
            if len(selected)!=2 or {tuple(r["goal_m"]) for r in selected}!=set(REQUIRED_GOALS):
                raise ValueError("Incomplete required goal roster")
            if all(r[field]=="pass" for r in selected):
                result.append(dict(design=name,method=method))
    return result


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Unexpected quarter-second archive")
    old=json.loads(raw)
    source=parent.source
    arms={name:source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),delta)
          for name,delta in source.static.source.stations.DESIGNS}
    rows=[]
    for case in old["results"]:
        arm=arms[case["design"]]
        if source.digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Design does not match archived plant")
        row={k:v for k,v in case.items() if k not in ("run","status")}
        run=case["run"]
        row.update(status_250ms=case["status"], archived_run_sha256=source.digest(run) if run else None,
                   status_500ms=case["status"], achieved_250ms=None, achieved_500ms=None)
        if run is not None:
            trace=run["rigid"]["trace"]
            if not run["rigid"]["completed"] or trace[0]["q_rad"]!=old["seed_q_rad"]:
                raise ValueError("No complete saved reference or changed seed")
            extended=replay(arm,old["seed_q_rad"],trace[-1]["reference_q_rad"],case["goal_m"],16)
            beam=parent.beam.evaluate(arm,extended,old["stress_limit_pa"],old["tip_displacement_limit_m"])
            row.update(achieved_250ms={k:v for k,v in run["beam"].items() if k!="samples"},
                       achieved_500ms=dict(rigid=extended,beam=beam),status_500ms=beam["status"])
        rows.append(row)
    return dict(schema="daedalus.design_support_duration.v1",source_sha256=SOURCE_SHA,
                protocol={k:old[k] for k in ("cap_nm","controller_hz","plant_hz","seed_q_rad","payload_kg",
                             "goal_limit_m","stress_limit_pa","tip_displacement_limit_m","test_goals_sha256",
                             "training_file_sha256","split")},required_goals_m=REQUIRED_GOALS,
                eligible_250ms=select(rows,"status_250ms"),eligible_500ms=select(rows,"status_500ms"),rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracking_report")
    print(json.dumps(study(parser.parse_args().tracking_report),sort_keys=True,indent=2,allow_nan=False))
