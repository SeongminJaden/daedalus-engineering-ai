"""Paired sampled-data tracking of frozen policy-generated joint references."""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.forward import forward_dynamics
from physics.dynamics.equations import gravity_torques
from . import embodiment_behavior_clone_timing as timing

dynamics = timing.dynamics
bc = dynamics.bc
PAIR = "c5a3ce0dad431b0a1437f4fab0670458d1643520a314e4dcc02cd31e07d93248"
TIMING_SHA = "59b8088b1b816a8abdce8fb1fdad89c1cb0d11e2282989368dfbc8e4b931ae09"
HZ = 48
KP, KD = 36., 12.
GOAL_TOL_M = .001


def reference(knots, tick):
    seg = min(tick//24,2)
    return dynamics.quintic(knots[seg],knots[seg+1],(tick-24*seg)/24,.5)


def midpoint_step(arm, q, v, applied, dt, *, plant_acceleration=None):
    solve = forward_dynamics if plant_acceleration is None else plant_acceleration
    a0 = solve(arm, q, v, applied, 2700.)
    v_mid = v + .5*dt*a0
    a_mid = solve(arm, q + .5*dt*v, v_mid, applied, 2700.)
    return q + dt*v_mid, v + dt*a_mid


def requested_torque(model, q, v, acceleration, gravity_model=None):
    torque = dynamics.inverse_dynamics(model,q,v,acceleration,2700.)
    if gravity_model is not None:
        torque = torque + (gravity_torques(gravity_model,q,2700.) - gravity_torques(model,q,2700.))
    return torque


def simulate(arm, knots, goal, substeps, *, limit_nm=dynamics.LIMIT_NM, integrator="semi_implicit_euler",
             controller_arm=None, gravity_model=None, plant_acceleration=None, controller_torque=None):
    if integrator not in ("semi_implicit_euler", "explicit_midpoint"):
        raise ValueError("Unknown plant integrator")
    if substeps not in (1,2,4,8) or not math.isfinite(limit_nm) or limit_nm <= 0:
        raise ValueError("Invalid integration settings")
    model = arm if controller_arm is None else controller_arm
    torque_fn = requested_torque if controller_torque is None else controller_torque
    solve = forward_dynamics if plant_acceleration is None else plant_acceleration
    step_midpoint = midpoint_step if plant_acceleration is None else partial(midpoint_step, plant_acceleration=solve)
    dt = 1/(HZ*substeps)
    q, v = knots[0].copy(), np.zeros(arm.dof)
    clipped=0
    peak=0.
    samples=[]
    termination="complete"
    elapsed=0.
    for tick in range(73):
        target, speed, accel = reference(knots,tick)
        actual = forward_kinematics(arm,q).tool_position()
        miss = math.dist(actual, forward_kinematics(arm,target).tool_position())
        samples.append(dict(time_s=tick/HZ, tracking_error_m=miss))
        if tick==72:
            break
        request = torque_fn(model,q,v,accel+KP*(target-q)+KD*(speed-v),gravity_model)
        if not np.isfinite(request).all():
            termination="nonfinite_request"
            break
        applied = np.clip(request,-limit_nm,limit_nm)
        clipped += int(np.any(request!=applied))
        peak=max(peak,float(np.max(abs(request))))
        for step in range(substeps):
            if integrator == "explicit_midpoint":
                q,v = step_midpoint(arm,q,v,applied,dt)
            else:
                acceleration = solve(arm,q,v,applied,2700.)
                v=v+acceleration*dt
                q=q+v*dt
            elapsed=(tick+(step+1)/substeps)/HZ
            if not np.isfinite(q).all() or not np.isfinite(v).all():
                termination="nonfinite_state"
                break
            if not arm.within_limits(q,tol=0.):
                termination="joint_travel"
                break
        if termination!="complete":
            break
    complete=termination=="complete"
    endpoint=math.dist(actual,goal) if complete else None
    rms=math.sqrt(sum(s["tracking_error_m"]**2 for s in samples)/len(samples))
    checks=dict(completed=complete, tracking=complete and rms<=GOAL_TOL_M,
                actuator=clipped==0 and termination!="nonfinite_request",
                endpoint=complete and endpoint<=GOAL_TOL_M)
    return dict(substeps=substeps,plant_dt_s=dt,elapsed_s=elapsed,termination=termination,
                checks=checks,passes=all(checks.values()),clipped_updates=clipped,
                requested_peak_nm=peak,requested_margin_nm=limit_nm-peak,
                matched_tick_count=len(samples),tracking_rms_m=rms,
                peak_tracking=max(samples,key=lambda s:s["tracking_error_m"]),
                endpoint_goal_error_m=endpoint,final_q_rad=q.tolist() if complete else None,
                samples=samples)


def study():
    prior=dynamics.load("embodiment-behavior-clone-timing-v1.json",TIMING_SHA)
    src=dynamics.load(dynamics.SOURCE,prior["source_file_sha256"])
    pair=next(p for p in src["pairs"] if p["pair_id"]==PAIR)
    arm=bc._changed_forearm_length(bc.build_arm(),pair["forearm_change_m"])
    if pair["design_sha256"]!=bc._digest(arm.model_dump(mode="json")) or src["split"]!="development":
        raise ValueError("Unexpected geometry or split")
    goal=next(t["xyz_m"][-1] for t in bc.tasks("development") if t["task_id"]==pair["task_id"])
    results={}
    for name,policy in pair["policies"].items():
        control=next(r for r in prior["rows"] if r["pair_id"]==PAIR and r["policy"]==name)
        if control["trajectory_sha256"]!=bc._digest([pair["design_sha256"],pair["task_id"],name,policy["knots"]]):
            raise ValueError("Reference trajectory changed")
        knots=np.array([k["q_rad"] for k in policy["knots"]])
        coarse,fine=[simulate(arm,knots,goal,n) for n in (1,2)]
        both=coarse["checks"]["completed"] and fine["checks"]["completed"]
        results[name]=dict(trajectory_sha256=control["trajectory_sha256"], coarse=coarse,fine=fine,
                           fine_minus_coarse={k:fine[k]-coarse[k] for k in
                           ("tracking_rms_m","endpoint_goal_error_m","requested_peak_nm")} if both else None)
    return bc.seal(dict(schema="daedalus.bc_feedback.v1",timing_file_sha256=TIMING_SHA,
                        knots_file_sha256=prior["source_file_sha256"],checkpoint_sha256=src["checkpoint_sha256"],
                        teacher_sha256=src["teacher_sha256"],pair_id=PAIR,design_sha256=pair["design_sha256"],
                        task_id=pair["task_id"],forearm_change_m=pair["forearm_change_m"],goal_base_m=goal,
                        control_hz=HZ,kp_s2=KP,kd_s=KD,limit_nm=dynamics.LIMIT_NM,endpoint_limit_m=GOAL_TOL_M,
                        exploratory_tracking_rms_limit_m=GOAL_TOL_M,results=results,
                        scope="Development reference arm at the pair with least archived torque headroom. "
                        "Each policy supplies frozen 0.5 s reference knots. Feedback is a common computed-torque "
                        "tracker with perfect state and model, held clipped torque and semi-implicit Euler. "
                        "Tracking is actual versus reference tool position on control ticks. Endpoint is actual "
                        "versus the task goal at 1.5 s. No payload, friction, contact or hardware validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
