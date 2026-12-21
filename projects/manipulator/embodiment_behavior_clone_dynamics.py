"""Sample inverse dynamics on prescribed rest-to-rest development trajectories."""
import json
import math

import numpy as np
from physics.dynamics.equations import inverse_dynamics

from . import embodiment_behavior_clone as bc
from .embodiment_transfer_fixture import load

SOURCE = "embodiment-behavior-clone-residuals-v1.json"
SOURCE_SHA = "ee4ae2373a8ed3048374031f7a9cbf4e4ced56debf6081ffe324399f897aa419"
SUBDIVISIONS = 24
LIMIT_NM = 10.


def quintic(a, b, u, dt):
    delta = b-a
    s = u**3*(10-15*u+6*u*u)
    return (a+s*delta, 30*u*u*(1-u)**2*delta/dt,
            60*u*(1-u)*(1-2*u)*delta/dt**2)


def assess(arm, pair, name):
    trial = pair["policies"][name]
    knots = trial["knots"]
    digest = bc._digest([pair["design_sha256"], pair["task_id"], name, knots])
    if digest != trial["trajectory_sha256"]:
        raise ValueError("Joint trajectory changed")
    if not trial["passes"]:
        return dict(status="upstream_failure",trajectory_sha256=digest)
    joints = arm.actuated_joints()
    times = [k["time_s"] for k in knots]
    q = np.asarray([k["q_rad"] for k in knots])
    if times != [0, .5, 1, 1.5] or q.shape != (4,len(joints)) or not np.isfinite(q).all():
        raise ValueError("Invalid trajectory clock or joint coordinates")
    tau, clock = [], []
    for seg, (a,b) in enumerate(zip(q,q[1:])):
        dt = times[seg+1]-times[seg]
        for j in range(int(seg!=0),SUBDIVISIONS+1):
            u = j/SUBDIVISIONS
            pos,vel,acc = quintic(a,b,u,dt)
            tau.append(inverse_dynamics(arm,pos,vel,acc,2700.))
            clock.append(times[seg]+u*dt)
    tau = np.asarray(tau)
    if not np.isfinite(tau).all():
        raise ValueError("Nonfinite inverse dynamics result")
    per_axis = []
    for i,joint in enumerate(joints):
        span = float(max(abs(np.diff(q[:,i]))))
        index = int(abs(tau[:,i]).argmax())
        signed = float(tau[index,i])
        lo, hi = float(q[:,i].min()), float(q[:,i].max())
        per_axis.append(dict(joint=joint.name, min_q_rad=lo, max_q_rad=hi,
                             travel_margin_rad=min(lo-joint.lower_limit,joint.upper_limit-hi),
                             total_travel_rad=float(sum(abs(np.diff(q[:,i])))),
                             peak_speed_rad_s=span*1.875/bc.DT,
                             peak_acceleration_rad_s2=span*(10/math.sqrt(3))/bc.DT**2,
                             signed_peak_torque_nm=signed, peak_torque_time_s=clock[index],
                             torque_margin_nm=LIMIT_NM-abs(signed)))
    binding=min(per_axis,key=lambda r:r["torque_margin_nm"])
    passed=all(r["travel_margin_rad"]>=0 and r["torque_margin_nm"]>=0 for r in per_axis)
    return dict(status="pass" if passed else "fail",trajectory_sha256=digest,
                samples=len(tau),joints=per_axis,minimum_torque_margin_nm=binding["torque_margin_nm"],
                limiting_joint=binding["joint"],peak_speed_rad_s=max(r["peak_speed_rad_s"] for r in per_axis),
                peak_acceleration_rad_s2=max(r["peak_acceleration_rad_s2"] for r in per_axis))


def study():
    src = load(SOURCE,SOURCE_SHA)
    if src["split"] != "development" or src["checkpoint_sha256"] != bc.CHECKPOINT_SHA:
        raise ValueError("Unexpected split or checkpoint")
    pairs = []
    for pair in src["pairs"]:
        arm = bc._changed_forearm_length(bc.build_arm(),pair["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != pair["design_sha256"] or [
                j.name for j in arm.actuated_joints()] != pair["joint_names"]:
            raise ValueError("Wrong arm or joint order")
        policies = {name:assess(arm,pair,name) for name in ("teacher","learned")}
        a,b=policies["teacher"],policies["learned"]
        delta = None if any(p["status"]=="upstream_failure" for p in (a,b)) else {
            key:b[key]-a[key] for key in ("minimum_torque_margin_nm","peak_speed_rad_s","peak_acceleration_rad_s2")}
        pairs.append(dict(pair_id=pair["pair_id"],task_id=pair["task_id"],design_sha256=pair["design_sha256"],
                          forearm_change_m=pair["forearm_change_m"],policies=policies,learned_minus_teacher=delta))
    return bc.seal(dict(schema="daedalus.bc_prescribed_dynamics.v1",source_sha256=SOURCE_SHA,
                        checkpoint_sha256=src["checkpoint_sha256"],teacher_sha256=src["teacher_sha256"],
                        split="development", pairs=pairs, torque_limit_per_joint_nm=LIMIT_NM,
                        density_kg_m3=2700.,payload_kg=0.,samples_per_s=SUBDIVISIONS/bc.DT,
                        scope="Three 0.5 s rest-to-rest quintic joint moves, zero speed and acceleration at each knot. "
                        "Pass requires joint travel and sampled output torque within inclusive limits. Travel, speed "
                        "and acceleration extrema are analytic. No speed or acceleration limits registered here. "
                        "Rigid-link inverse dynamics uses zero friction and no rotor inertia. Inter-sample torque "
                        "peaks, closed-loop tracking, collisions and hardware remain unassessed."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
