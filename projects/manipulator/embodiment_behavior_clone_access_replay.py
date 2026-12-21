"""Continuous aligned feedback from the calibration hold through the fixed workpiece task."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from scipy.spatial.transform import Rotation
from . import embodiment_behavior_clone_fixed_clearance as clearance

prior = clearance.previous
fb, model = prior.fb, prior.model
SOURCE="embodiment-behavior-clone-fixed-access-v1.json"
SOURCE_SHA="8a14f04d2ae8fdedc1bc47d9d1a85a9c1c19a86faacb31d3a5f7f4f748742d1e"


def phase(arm, state, ref, steps, delta):
    q,v=state
    solve=partial(model.acceleration,delta=delta)
    actual,commands,errors,angles=[],[],[],[]
    peak=0.
    clips=0
    status="complete"
    for i,(target,speed,accel) in enumerate(ref):
        actual.append(q.copy())
        commands.append(target)
        current,desired=[forward_kinematics(arm,x).tool for x in (q,target)]
        errors.append(float(np.linalg.norm(current[:3,3]-desired[:3,3])))
        angles.append(float(Rotation.from_matrix(current[:3,:3]@desired[:3,:3].T).magnitude()))
        if i==len(ref)-1:
            break
        request=model.torque(arm,q,v,accel+fb.KP*(target-q)+fb.KD*(speed-v),None,delta=delta)
        if not np.isfinite(request).all():
            status="nonfinite_request"
            break
        peak=max(peak,float(max(abs(request))))
        applied=np.clip(request,-10.,10.)
        clips+=int(np.any(applied!=request))
        for step in range(steps):
            q,v=fb.midpoint_step(arm,q,v,applied,1/(fb.HZ*steps),plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                status="nonfinite_or_joint_travel"
                break
        if status!="complete":
            break
    return (q,v),actual,commands,dict(termination=status,sample_count=len(actual),
        commanded_path_tracking_rms_m=math.sqrt(np.mean(np.square(errors))),peak_command_position_error_m=max(errors),
        final_command_position_error_m=errors[-1] if status=="complete" else None,
        max_angle_vs_command_rad=max(angles),requested_headroom_nm=10.-peak,clipped_updates=clips)


def run(steps):
    access=fb.dynamics.load(SOURCE,SOURCE_SHA)
    ideal=fb.dynamics.load(clearance.SOURCE,clearance.SOURCE_SHA)
    clear=fb.dynamics.load("embodiment-behavior-clone-fixed-clearance-v1.json",access["source_sha256"])
    pose=fb.dynamics.load(prior.SOURCE,access["pose_sha256"])
    targets=fb.dynamics.load(prior.replay.SOURCE,pose["position_archive_sha256"])
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    original=np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    full=np.array([r["q_rad"] for r in pose["pose_knots"]])
    start,end=np.asarray(access["routes"]["direct"]["knots_rad"])
    if (not np.array_equal(end,full[0]) or not access["routes"]["direct"]["passes"] or
        access["plant_sha256"]!=key or ideal["source_sha256"]!=access["pose_sha256"] or
        clear["source_sha256"]!=clearance.SOURCE_SHA or access["duration_s"]!=2.):
        raise ValueError("Changed handoff or frozen controller")
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    ref=[fb.dynamics.quintic(start,end,i/96,2.) for i in range(97)]
    state,actual,commands,approach=phase(arm,(start,np.zeros(arm.dof)),ref,steps,delta)
    approach["clearance"]=clearance.compare(arm,original[0],actual,commands,approach["termination"]=="complete")
    row=dict(approach=approach,handoff=None,task=None)
    if approach["termination"]!="complete":
        return row
    q,v=state
    row["handoff"]=dict(q_rad=q.tolist(),v_rad_s=v.tolist(),joint_error_rad=(q-end).tolist(),
                        max_joint_speed_rad_s=float(max(abs(v))),time_s=2.)
    task_ref=[fb.reference(full,tick) for tick in range(73)]
    _,actual,commands,task=phase(arm,state,task_ref,steps,delta)
    if not np.array_equal(actual[0],q):
        raise ValueError("Lost handoff state")
    goals=np.array([r["world_task_goal_m"] for r in targets["rows"]])
    task.update(prior.replay.score(arm,actual,original,full,goals))
    complete=task["termination"]=="complete"
    task["fixed_goal_error_m"]=task["knot_errors"][-1]["task_error_m"] if complete else None
    task["clearance"]=clearance.compare(arm,original[0],actual,commands,complete)
    task["checks"]=dict(completed=complete,tracking=complete and task["commanded_path_tracking_rms_m"]<=fb.GOAL_TOL_M,
                        endpoint=complete and task["fixed_goal_error_m"]<=fb.GOAL_TOL_M,
                        actuator=task["clipped_updates"]==0,clearance=task["clearance"]["observed_sampled_pass"])
    task["passes"]=all(task["checks"].values())
    hz=str(fb.HZ*steps)
    baseline=ideal["rates_hz"][hz]["full_pose"]
    task["minus_ideal_start"]=prior.difference(task,baseline)
    mins=clear["rates"][hz]["minima"]["observed"]
    task["clearance_minus_ideal_minima_m"]={k:task["clearance"]["minima"]["observed"][k]["margin_m"]-s["margin_m"]
                                            for k,s in mins.items()}
    row["task"]=task
    return row


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates=dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_access_replay.v1",source_sha256=SOURCE_SHA,
        ideal_replay_sha256=clearance.SOURCE_SHA,control_hz=fb.HZ,rates_hz=rates,
        scope="Start at rest at the mirrored hold, apply 96 approach and 72 task feedback updates. Joint "
              "positions and velocities carry through the 2 s boundary. The actuator holds clipped torque "
              "on each control interval. Geometry uses recorded 48 Hz states including the shared handoff. "
              "Position task and tracking limits apply on the task phase. Approach errors and rotations "
              "are diagnostic. Direct rigid simulation only; swept contacts and hardware are unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
