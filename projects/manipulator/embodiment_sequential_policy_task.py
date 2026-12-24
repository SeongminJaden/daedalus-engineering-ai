"""Two sequential policy requests with achieved-state observations and continuous rigid joint state."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_design_support_new_start as transfer
from . import embodiment_short_length_schedule as schedule

source=transfer.source
GOALS=((.501,.153,.003),(.492,.158,.006))
TASK=dict(schema="daedalus.sequential_policy_task.v1",seed_q_rad=transfer.SEED,goals_m=GOALS,
          deadlines_s=(.625,1.25),frame="arm_base",split="authored_synthetic_evaluation",
          provenance="Two ordered synthetic goals declared before inference; no policy fitting.")
FIT_SHA=transfer.duration.parent.SOURCE_SHA


def leg(plant, seed, velocity, endpoint, goal):
    q0,q1 = np.array(seed),np.array(endpoint)
    q,v = q0.copy(),np.array(velocity,dtype=float)
    trace,stop,clips = [],None,0
    for tick in range(21):
        ref,speed,acc = schedule.parent.beam.tracking.prior.state(q0,q1,tick/20,.625)
        error = math.dist(forward_kinematics(plant,q).tool_position(),goal)
        row = dict(time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                   task_error_m=error,command=None)
        trace.append(row)
        if tick==20:
            break
        desired = acc+schedule.servo.KP*(ref-q)+schedule.servo.KD*(speed-v)
        requested = schedule.servo.requested_torque(plant,q,v,desired)
        if not np.isfinite(requested).all():
            stop=dict(tick=tick,substep=0,reason="nonfinite_command")
            break
        applied = np.clip(requested,-4.,4.)
        saturated = np.flatnonzero(requested!=applied).tolist()
        clips += bool(saturated)
        row["command"]=dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=saturated)
        for substep in range(1,9):
            q,v=schedule.servo.midpoint_step(plant,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not plant.within_limits(q,tol=0.):
                stop=dict(tick=tick,substep=substep,reason="nonfinite_or_joint_travel")
                break
        if stop:
            break
    return dict(cap_nm=4.,stop=stop,completed=stop is None,trace=trace,clipped_commands=clips,
                terminal_task_error_m=error if stop is None else None,goal_pass=error<=.001 if stop is None else None)


def route(arm,model,design_sha):
    q=list(transfer.SEED)
    v=[0.]*6
    rows=[]
    blocked=False
    for i,goal in enumerate(GOALS):
        row=dict(index=i,goal_m=goal,deadline_s=TASK["deadlines_s"][i],start_s=i*.625,
                 request=None,gate=None,ik=None,run=None,beam=None,status="blocked_by_prior_waypoint")
        rows.append(row)
        if blocked:
            continue
        xyz=forward_kinematics(arm,q).tool_position().tolist()
        req=source.gate.adapter.make_request(xyz,list(goal))
        if any(np.array_equal(np.subtract(goal,xyz),x) for x in model["support"]):
            raise ValueError("Evaluation displacement equals a fitting sample")
        gate=source.issue(model,req,design_sha)
        row.update(request=req,gate=gate,start_q_rad=q,start_qd_rad_s=v,status="abstained")
        blocked=True
        if gate["command_m"] is None:
            continue
        ik=source.panel.prior.retarget(arm,q,gate["command_m"],goal)
        row.update(ik=ik,status="ik_unavailable")
        if ik["status"]!="converged" or not ik["within_limits"]:
            continue
        run=leg(arm,q,v,ik["q_rad"],goal)
        screen=schedule.parent.beam.evaluate(arm,run,source.CAPS["peak_root_stress_pa"],source.CAPS["peak_tip_displacement_m"])
        row.update(run=run,beam=screen,status="stopped" if not run["completed"] else screen["status"])
        if row["status"]=="pass":
            last=run["trace"][-1]
            q,v=last["q_rad"],last["qd_rad_s"]
            blocked=False
    return dict(rows=rows,completed_waypoints=sum(r["status"]=="pass" for r in rows),
                task_pass=all(r["status"]=="pass" for r in rows))


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FIT_SHA:
        raise ValueError("Wrong fitted-model source")
    fit=json.loads(raw)
    train=(source.gate.data/source.bc.TRAIN).read_bytes()
    if hashlib.sha256(train).hexdigest()!=fit["training_file_sha256"]:
        raise ValueError("Wrong training source")
    training_goals={tuple(s["goal_xyz"]) for e in json.loads(train)["episodes"] for s in e["samples"]}
    cases=[]
    for name,delta in (("short",-.02),("nominal",0.)):
        record=next(r for r in fit["rows"] if r["design"]==name)
        model=record["model"]
        arm=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),delta)
        design_sha=source.digest(arm.model_dump(mode="json"))
        if source.digest(model)!=record["model_sha256"] or model["design_sha256"]!=design_sha:
            raise ValueError("Different fitted model or design")
        prohibited=training_goals|{tuple(r["goal_xyz"]) for r in record["training_records"]}|set(source.TEST_GOALS)|set(transfer.GOALS)
        if set(GOALS)&prohibited:
            raise ValueError("Repeated training or earlier evaluation goal")
        cases.append(dict(design=name,design_sha256=design_sha,policy_sha256=record["model_sha256"],
                          **route(arm,model,design_sha)))
    return dict(schema="daedalus.sequential_policy_execution.v1",fit_sha256=FIT_SHA,
                base_checkpoint=fit["baseline_contract"]["checkpoint_sha256"],training_sha256=fit["training_file_sha256"],
                task=TASK,task_sha256=source.digest(TASK),control_hz=32,plant_hz=256,cap_nm=4.,
                payload_kg=0.,limits=dict(goal_error_m=.001,stress_pa=1e5,tip_displacement_m=.5e-6),cases=cases)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit_report")
    print(json.dumps(study(parser.parse_args().fit_report),sort_keys=True,indent=2,allow_nan=False))
