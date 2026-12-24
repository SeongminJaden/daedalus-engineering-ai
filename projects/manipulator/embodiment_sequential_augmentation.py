"""Train a new short-arm displacement adapter and compare two frozen models on a fresh ordered task."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_policy_task as sequential

source = sequential.source
GOALS=((.512,.162,.002),(.506,.158,.006))
TASK=dict(schema="daedalus.augmented_two_waypoints.v1",seed_q_rad=sequential.transfer.SEED,
          goals_m=GOALS,deadlines_s=(.625,1.25),frame="arm_base",split="pilot_predeclared_evaluation")
TRAIN_DELTAS=tuple(itertools.product((-.055,.055),(-.035,.035),(-.025,.025)))
TRAIN_POSES=((.12,-.6,.82,0.,-.3,0.),(-.14,-.35,.92,.1,-.4,0.),(.15,-.65,1.1,-.05,-.25,.02),
             (-.1,-.42,.75,.07,-.36,0.),(.17,-.53,.84,-.09,-.45,.03),(-.19,-.67,.85,.11,-.32,0.),
             (.11,-.59,1.05,-.08,-.39,.05),(-.15,-.57,.88,.03,-.48,-.02))


def augment(arm,record,train,teacher):
    source.bc.verify(train)
    ds=source.digest(arm.model_dump(mode="json"))
    if ("synthetic_training" not in train["permitted_use"] or any(e["task"]["split"]!="train" for e in train["episodes"])
        or teacher["content_sha256"]!=train["teacher_sha256"] or source.digest(record["model"])!=record["model_sha256"]
        or ds!=record["model"]["design_sha256"] or any(r["split"]!="train" for r in record["training_records"])):
        raise ValueError("Unverified training lineage")
    extra=[]
    for q,d in zip(TRAIN_POSES,TRAIN_DELTAS,strict=True):
        if not arm.within_limits(q,tol=0.):
            raise ValueError("Invalid training posture")
        xyz=forward_kinematics(arm,q).tool_position()
        goal=xyz+np.array(d)
        extra.append(dict(split="train",q_rad=q,tool_xyz=xyz.tolist(),goal_xyz=goal.tolist(),
                          action_m=(teacher["gain"]*(goal-xyz)).tolist()))
    rows=[s for ep in train["episodes"] for s in ep["samples"]]+record["training_records"]+extra
    x=np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in rows])
    y=np.array([r["action_m"] for r in rows])
    w=np.array(record["model"]["weights"])
    correction=np.linalg.solve(x.T@x+source.bc.RIDGE*np.eye(3),x.T@(y-x@w))
    model=dict(schema="daedalus.sequential_augmented_policy.v1",design_sha256=ds,weights=np.round(w+correction,12).tolist(),
               ridge_m2=source.bc.RIDGE,support=np.unique(x,axis=0).tolist(),training_sha256=source.digest(rows),
               parent_model_sha256=record["model_sha256"])
    return model,extra,rows


def route(arm,model,training_inputs):
    q=list(TASK["seed_q_rad"])
    v=[0.]*6
    rows=[]
    for i,goal in enumerate(GOALS):
        row=dict(index=i,goal_m=goal,deadline_s=TASK["deadlines_s"][i],start_time_s=.625*i,
                 request=None,gate=None,ik=None,run=None,beam=None,status="blocked_by_prior_waypoint")
        if rows and rows[-1]["status"]!="pass":
            rows.append(row)
            continue
        rows.append(row)
        xyz=forward_kinematics(arm,q).tool_position().tolist()
        request=source.gate.adapter.make_request(xyz,list(goal))
        if any(np.array_equal(np.subtract(goal,xyz),x) for x in training_inputs):
            raise ValueError("Queried evaluation displacement occurs in fitting inputs")
        gate=source.issue(model,request,model["design_sha256"])
        row.update(request=request,gate=gate,start_q_rad=q,start_qd_rad_s=v,status="abstained")
        if gate["command_m"] is None:
            continue
        ik=source.panel.prior.retarget(arm,q,gate["command_m"],goal)
        row.update(ik=ik,status="ik_unavailable")
        if ik["status"]!="converged" or not ik["within_limits"]:
            continue
        run=sequential.leg(arm,q,v,ik["q_rad"],goal)
        screen=sequential.schedule.parent.beam.evaluate(arm,run,source.CAPS["peak_root_stress_pa"],source.CAPS["peak_tip_displacement_m"])
        row.update(run=run,beam=screen,status=screen["status"] if run["completed"] else "stopped")
        if row["status"]=="pass":
            q,v=run["trace"][-1]["q_rad"],run["trace"][-1]["qd_rad_s"]
    return dict(model_sha256=source.digest(model),rows=rows,task_pass=all(r["status"]=="pass" for r in rows))


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sequential.FIT_SHA:
        raise ValueError("Incorrect fitted report")
    parent=json.loads(raw)
    raw=(source.gate.data/source.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=parent["training_file_sha256"]:
        raise ValueError("Incorrect original training file")
    record=next(r for r in parent["rows"] if r["design"]=="short")
    arm=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),-.02)
    model,extra,rows=augment(arm,record,json.loads(raw),source.bc.teacher())
    if set(GOALS)&({tuple(r["goal_xyz"]) for r in rows}|set(sequential.GOALS)|set(source.TEST_GOALS)|set(sequential.transfer.GOALS)):
        raise ValueError("Evaluation goal overlaps training or earlier test")
    return dict(schema="daedalus.sequential_augmentation_study.v1",task=TASK,task_sha256=source.digest(TASK),
                prior_blocked_route_role="development_only",parent_fit_sha256=sequential.FIT_SHA,
                teacher_sha256=parent["teacher_sha256"],training_file_sha256=parent["training_file_sha256"],
                provenance="Project-authored ideal synthetic point-displacement lessons authorized for training.",
                extra_training=extra,training_samples=len(rows),model=model,
                control_hz=32,plant_hz=256,cap_nm=4.,payload_kg=0.,goal_limit_m=.001,
                stress_limit_pa=source.CAPS["peak_root_stress_pa"],tip_limit_m=source.CAPS["peak_tip_displacement_m"],
                original=route(arm,record["model"],model["support"]),augmented=route(arm,model,model["support"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit_report")
    print(json.dumps(study(parser.parse_args().fit_report),sort_keys=True,indent=2,allow_nan=False))
