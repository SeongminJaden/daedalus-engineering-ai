"""Timed synthetic development rollout comparing a gain-one teacher and a frozen XYZ clone.

Joint increments are speed-limited IK steps. Each update assesses static gravity torque;
there is no inertial plant, acceleration limit, torque servo or hardware model. The clone
is evaluated as the ungated checkpoint map, with training-hull extrapolation flagged.
"""
import hashlib
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_frozen_clone_adapter as adapter
from . import embodiment_demo_ik_schedule as source
from . import embodiment_rollout as rollout

DT = .05
TORQUE = [10.]*6
TEACHER = "embodiment-policy-v1.json"
TRAIN_FILE_SHA = "3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093"
TEACHER_FILE_SHA = "7ac513461dff3a517b90a5e7df5cb0e864dd3f0120da57359f74da84b19dbf23"


def run(arm, change, samples, policy, planes):
    rows = []
    q = np.asarray(rollout.SEED)
    for i,(t,h,goal) in enumerate(rollout._schedule(samples,DT)):
        before = q.copy()
        tool = rollout.forward_kinematics(arm,q).tool_position()
        delta = goal-tool
        outside = float(np.max(planes[:,:3]@delta+planes[:,3]))>1e-12
        request = response = None
        if policy=="clone":
            request = adapter.make_request(tool.tolist(),goal.tolist())
            response = adapter.infer(request)
            command = response["command_target_xyz_m"]
        elif policy=="teacher":
            command = (tool+delta).tolist()
        else:
            raise ValueError("Unknown policy")
        ik = None
        clipped = False
        if h:
            ik = rollout.solve_position(arm,command,q,.005,TORQUE,100,2700.)
            wanted = np.asarray(ik["retarget_q_rad"])-q
            applied = np.clip(wanted,-h,h)
            clipped = bool(np.any(wanted!=applied))
            q = q+applied
        actual = rollout.forward_kinematics(arm,q).tool_position()
        torque = rollout.joint_torques(arm,q,2700.)
        error = math.dist(actual,goal)
        within = bool(arm.within_limits(q,tol=0.))
        rows.append(dict(tick=i,time_s=float(t),dt_s=h,q_before_rad=before.tolist(),q_rad=q.tolist(),
                         velocity_rad_s=((q-before)/h).tolist() if h else None,
                         speed_clipped=clipped,tool_before_m=tool.tolist(),goal_m=goal.tolist(),
                         request=request,response=response,command_m=command,ik=ik,actual_m=actual.tolist(),
                         outside_training_displacement_hull=outside,error_m=error,goal_pass=error<=.005,
                         within_joint_limits=within,static_holding_nm=torque.tolist(),
                         torque_pass=bool(np.all(np.abs(torque)<=TORQUE))))
        if not within:
            break
    return dict(policy=policy,change_m=change,design_sha256=rollout._digest(arm.model_dump(mode="json")),
                trace_sha256=rollout._digest(rows),terminal_tick=rows[-1]["tick"],
                termination="completed" if within else "joint_limit",terminal_goal_pass=rows[-1]["goal_pass"],
                failed_ticks=[r["tick"] for r in rows if not r["goal_pass"]],rows=rows)


def study():
    doc, demo_hash = rollout.load_demo(source.DATA/source.SOURCE,"development")
    teacher, teacher_hash = rollout.load_policy(source.DATA/TEACHER)
    raw = (source.DATA/adapter.bc.TRAIN).read_bytes()
    train = json.loads(raw)
    adapter.bc.verify(train)
    spec = adapter.contract()
    cp = json.loads((source.DATA/adapter.bc.CHECKPOINT).read_bytes())
    if (demo_hash!=source.SOURCE_HASH or "kinematic_rollout" not in doc["permitted_use"]
            or teacher_hash!=TEACHER_FILE_SHA or teacher["gain"]!=1.
            or hashlib.sha256(raw).hexdigest()!=TRAIN_FILE_SHA or train["content_sha256"]!=cp["train_sha256"]
            or any(e["task"]["split"]!="train" for e in train["episodes"])):
        raise ValueError("Unexpected demonstration permission, teacher or training lineage")
    inputs = [np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    planes = ConvexHull(np.unique(inputs,axis=0)).equations
    runs = []
    for change in (-.02,0.,.02):
        arm = rollout._changed_forearm_length(rollout.build_arm(),change)
        for policy in ("teacher","clone"):
            runs.append(run(arm,change,doc["samples"],policy,planes))
    return dict(schema="daedalus.demo_clone_rollout.v1",scope=__doc__,checkpoint_contract=spec,
                sources={source.SOURCE:demo_hash,TEACHER:teacher_hash,adapter.bc.TRAIN:TRAIN_FILE_SHA,
                         adapter.bc.CHECKPOINT:spec["checkpoint_file_sha256"]},
                training_content_sha256=cp["train_sha256"], split=doc["split"], demo_id=doc["demo_id"],
                trajectory_group_id=rollout._digest([doc["frame"],doc["units"],doc["samples"]]),
                dt_s=DT,speed_cap_rad_s=1.,static_torque_caps_nm=TORQUE,payload_kg=0.,
                density_kg_m3=2700.,position_tolerance_m=.005,initial_q_rad=rollout.SEED,runs=runs)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
