"""Kinematic feedback rollout with linearly interpolated, timestamped Cartesian references."""
import argparse
from fractions import Fraction
import json
import math

import numpy as np

from core.assembly import forward_kinematics, joint_torques
from .arm import build_arm
from .embodiment_cartesian import SEED
from .embodiment_demo import load_demo
from .embodiment_ik import solve_position
from .embodiment_policy import load_policy
from .embodiment_pilot import _digest
from .startup_torque import _changed_forearm_length


def _schedule(samples,dt):
    times = [Fraction(str(s["t"])) for s in samples]
    step = Fraction(str(dt))
    if sum(math.ceil((b-a)/step) for a,b in zip(times,times[1:]))>2000:
        raise ValueError("Rollout exceeds 2000 updates per design")
    yield times[0],0.,np.array(samples[0]["xyz"])
    for i,(start,end) in enumerate(zip(times,times[1:])):
        left,right = (np.asarray(s["xyz"]) for s in samples[i:i+2])
        now = start
        while now<end:
            following = min(end,now+step)
            fraction = float((following-start)/(end-start))
            yield following,float(following-now),left+fraction*(right-left)
            now = following


def _braking_velocity(distance,velocity,h,accelerations,speeds):
    """Reserve stopping distance beyond this update for each frozen joint target."""
    direction = np.sign(distance)
    a = np.asarray(accelerations)
    # h*(v0+v1)/2 + v1^2/(2*a) <= distance, in the target direction.
    remaining = np.maximum(0.,np.abs(distance)-h*direction*velocity/2)
    half = a*h/2
    speed = 2*a*remaining/(np.sqrt(half**2+2*a*remaining)+half)
    return direction*np.minimum(speed,speeds)


def rollout_rows(policy_path,demo_path,dt=.1,speeds=(1.,)*6,limits=(10.,)*6,expected_split=None,accelerations=None,braking=False,hold_s=0.,reference_arm=None,*,length_changes=(-.02,0.,.02),initial_q_rad=None):
    if braking and accelerations is None:
        raise ValueError("Braking requires explicit acceleration limits")
    if not math.isfinite(dt) or dt<=0:
        raise ValueError("dt must be finite and positive")
    for values in ((speeds,limits) if accelerations is None else (speeds,limits,accelerations)):
        if len(values)!=6 or any(not math.isfinite(v) or v<=0 for v in values):
            raise ValueError("Supply six finite positive ratings")
    policy,_ = load_policy(policy_path)
    demo,_ = load_demo(demo_path,expected_split)
    if "kinematic_rollout" not in demo["permitted_use"]:
        raise ValueError("Demonstration lacks kinematic_rollout permission")
    group = _digest([demo["frame"],demo["units"],demo["samples"]])
    if not math.isfinite(hold_s) or hold_s<0:
        raise ValueError("Final hold must be finite and nonnegative")
    samples = demo["samples"]
    if hold_s:
        end = Fraction(str(samples[-1]["t"]))+Fraction(str(hold_s))
        samples = [*samples,dict(t=end,xyz=samples[-1]["xyz"])]
    schedule = list(_schedule(samples,dt))
    reference = build_arm() if reference_arm is None else reference_arm
    for delta in length_changes:
        arm = _changed_forearm_length(reference,delta)
        design = _digest(arm.model_dump(mode="json"))
        run_id = _digest(["kinematic.v1",policy["content_sha256"],demo["content_sha256"],design,dt,list(speeds),list(limits)])
        if accelerations is not None:
            run_id = _digest(["constant_acceleration.v1",run_id,list(accelerations)])
        if braking:
            run_id = _digest(["stopping_distance.v1",run_id])
        if hold_s:
            run_id = _digest(["final_hold.v1",run_id,hold_s])
        velocity = np.zeros(6)
        q = np.array(SEED if initial_q_rad is None else initial_q_rad, dtype=float)
        if initial_q_rad is not None:
            if q.shape != (arm.dof,) or not np.isfinite(q).all() or not arm.within_limits(q,tol=0.):
                raise ValueError("Invalid initial joint position for this design")
            run_id = _digest(["initial_q_rad.v1",run_id,q.tolist()])
        all_limits_pass = True
        all_goals_pass = True
        for i,(t,h,goal) in enumerate(schedule):
            before = q.copy()
            observed = forward_kinematics(arm,q).tool_position()
            command = observed+policy["gain"]*(goal-observed)
            status = "initial_sample"
            clipped = False
            motion_fields = {}
            segment_within = True
            if accelerations is not None:
                motion_fields = dict(acceleration_limits_rad_s2=list(accelerations),qd_before_rad_s=velocity.tolist(),
                                     qd_rad_s=velocity.tolist(),interval_qdd_rad_s2=None,acceleration_clipped=False)
            if braking:
                motion_fields["velocity_strategy"] = "stopping_distance"
            if h:
                ik = solve_position(arm,command,q,.005,limits,100,2700.)
                status = ik["position_status"]
                requested = np.asarray(ik["retarget_q_rad"])-q
                motion = np.clip(requested,-np.asarray(speeds)*h,np.asarray(speeds)*h)
                clipped = bool(np.any(motion!=requested))
                if accelerations is not None:
                    desired = motion/h
                    if braking:
                        desired = _braking_velocity(requested,velocity,h,accelerations,speeds)
                    new_velocity = np.clip(desired,velocity-np.asarray(accelerations)*h,velocity+np.asarray(accelerations)*h)
                    acc = (new_velocity-velocity)/h
                    motion = (velocity+new_velocity)*h/2
                    # Constant acceleration can reverse direction inside a step.
                    for j,joint in enumerate(arm.actuated_joints()):
                        if velocity[j]*new_velocity[j]<0:
                            turn = q[j]-velocity[j]**2/(2*acc[j])
                            segment_within &= joint.lower_limit<=turn<=joint.upper_limit
                    motion_fields.update(qd_rad_s=new_velocity.tolist(),interval_qdd_rad_s2=acc.tolist(),
                                         acceleration_clipped=bool(np.any(new_velocity!=desired)))
                    velocity = new_velocity
                q = q+motion
            actual = forward_kinematics(arm,q).tool_position()
            torque = joint_torques(arm,q,2700.)
            within = bool(arm.within_limits(q,tol=0.))
            torque_ok = bool(np.all(np.abs(torque)<=limits))
            if accelerations is not None:
                motion_fields["interval_joint_limits_pass"] = bool(segment_within and within)
            all_limits_pass &= bool(segment_within and within and torque_ok)
            error = math.dist(actual,goal)
            all_goals_pass &= error<=.005
            stop = accelerations is not None and not (segment_within and within)
            terminal = i==len(schedule)-1 or stop
            if accelerations is not None:
                motion_fields["termination_reason"] = "joint_limit" if stop else "completed" if terminal else None
            yield dict(schema="daedalus.kinematic_rollout.v1",run_id=run_id,row_id=_digest([run_id,i]),
                       policy_sha256=policy["content_sha256"],demo_sha256=demo["content_sha256"],design_sha256=design,
                       trajectory_group_id=group,pair_id=_digest([group,dt,i]),joint_names=[j.name for j in arm.actuated_joints()],
                       assumed_density_kg_m3=2700.,payload_kg=0.,all_goals_so_far=all_goals_pass,
                       split=demo["split"],forearm_change_m=delta,step=i,time_s=float(t),elapsed_step_s=h,
                       configured_dt_s=dt,speed_limits_rad_s=list(speeds),torque_limits_nm=list(limits),
                       q_before_rad=before.tolist(),q_rad=q.tolist(),tool_before_m=observed.tolist(),
                       target_m=goal.tolist(),command_m=command.tolist(),command_status=status,speed_clipped=clipped,
                       tool_after_m=actual.tolist(),goal_error_m=error,position_tolerance_m=.005,
                       within_joint_limits=within,static_holding_torque_nm=torque.tolist(),torque_passes=torque_ok,
                       terminal=terminal,terminal_success=(all_limits_pass and error<=.005) if terminal else None,**motion_fields)
            if stop:
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--joint-speeds-rad-s",type=float,nargs=6,default=[1.]*6)
    parser.add_argument("--braking",action="store_true")
    parser.add_argument("--joint-accelerations-rad-s2",type=float,nargs=6)
    parser.add_argument("--holding-limits-nm",type=float,nargs=6,default=[10.]*6)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    parser.add_argument("--terminal-only",action="store_true")
    args = parser.parse_args()
    try:
        for row in rollout_rows(args.policy,args.demo,args.dt_s,args.joint_speeds_rad_s,args.holding_limits_nm,args.expect_split,args.joint_accelerations_rad_s2,args.braking):
            if args.terminal_only and not row["terminal"]:
                continue
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
