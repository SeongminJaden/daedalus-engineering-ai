"""Matched sampled feedback on the previously retimed development panel route."""
import json
import math
from fractions import Fraction

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_feedback as fb
from . import embodiment_cartesian_policy_retime as retime

SOURCE = ("embodiment-cartesian-policy-retime-v1.json",
          "0c7eb0a4a4eb1898ea296f37f60f657b809a62b6040df5890f8612f8652ba02a")
CONTROL_HZ = 40


def command_times(finish, phase=0.0):
    """Initialize at rest at zero, then command on the shifted periodic clock."""
    if not 0 <= phase < 1:
        raise ValueError("Command phase must be in [0, 1)")
    offset = Fraction(str(phase))
    times = [float((i + offset) / CONTROL_HZ) for i in range(math.ceil(finish * CONTROL_HZ))]
    return sorted({0.0, *(t for t in times if t < finish)})


def replay(arm, trial, dt, hz, *, hold_acceleration=None, command_phase=0.0):
    rows = trial["rows"]
    knots = [np.array(r["retained_q_rad"]) for r in rows]
    q, v = knots[0].copy(), np.zeros_like(knots[0])
    goals = {i*dt:i for i in range(len(knots))}
    finish = max(goals)
    updates = command_times(finish, command_phase)
    ticks = dict(zip(updates, updates[1:] + [finish]))
    # Splitting the plant integration at an exact deadline does not issue a new command.
    clock = sorted(set(goals) | set(ticks) | {i/hz for i in range(math.ceil(finish*hz))})
    commands, sites, failure = [], [], None
    for t,t1 in zip(clock,clock[1:]+[None]):
        if t in goals:
            i = goals[t]
            xyz = forward_kinematics(arm,q).tool_position()
            err = math.dist(xyz,rows[i]["goal_m"])
            sites.append(dict(site=i,time_s=t,error_m=err,passes=err<=.001,
                              tracking_error_m=math.dist(xyz,rows[i]["achieved_m"])))
        if t1 is None:
            break
        if t in ticks:
            i = min(int(t/dt),len(knots)-2)
            qr,vr,ar = retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
            if hold_acceleration is not None:
                end = ticks[t]
                ar = hold_acceleration(knots, dt, t, end, vr)
            tau = fb.requested_torque(arm,q,v,ar+fb.KP*(qr-q)+fb.KD*(vr-v))
            applied = np.clip(tau,-10.,10.)
            commands.append(dict(time_s=t,requested_nm=tau.tolist(),applied_nm=applied.tolist(),
                                 clipped=bool(np.any(tau!=applied))))
        q,v = fb.midpoint_step(arm,q,v,applied,t1-t)
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            failure=dict(time_s=t1,status="nonfinite_or_travel_failure")
            break
    for i in range(len(sites),len(knots)):
        sites.append(dict(site=i,time_s=i*dt,error_m=None,passes=None,tracking_error_m=None))
    return dict(plant_hz=hz,sites=sites,commands=commands,failure=failure,
                clipped_commands=sum(c["clipped"] for c in commands),passes_all=all(r["passes"] is True for r in sites))


def study():
    load = retime.policy.segments.load
    parent, routes = load(*SOURCE), load(*retime.SOURCE)
    if parent["source_sha256"]!=retime.SOURCE[1]:
        raise ValueError("Changed frozen knot source")
    cases=[]
    for c in parent["results"]:
        if c["split"] != "development":
            continue
        route, = (r for r in routes["records"] if r["record_id"] == c["record_id"])
        bc = retime.policy.learned.bc
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_delta_m"])
        if bc._digest(arm.model_dump(mode="json"))!=route["design_sha256"]:
            raise ValueError("Changed design")
        for name,control in c["policies"].items():
            dt = control["minimum_common_segment_s"]
            cases.append(dict(record_id=c["record_id"],task_id=c["task_id"],design_sha256=c["design_sha256"],
                              forearm_delta_m=c["forearm_delta_m"],policy=name,segment_s=dt,
                              reference_sha256=bc._digest(route["policies"][name]),open_loop_status=control["status"],
                              runs=[replay(arm,route["policies"][name],dt,hz) for hz in (400,800)] if dt else None))
    return dict(schema="daedalus.cartesian_retime_feedback.v1",retime_sha256=SOURCE[1],route_sha256=retime.SOURCE[1],
                split="development",control_hz=CONTROL_HZ,kp=fb.KP,kd=fb.KD,cases=cases,
                scope="One panel path, original exact policy-specific durations, initial rest at accepted first pose. "
                      "Matched unloaded rigid plant and computed torque; zero-order held clipped ±10 Nm. No mid-route "
                      "reset, no gain tuning, no delay, motor dynamics, collision or hardware model.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
