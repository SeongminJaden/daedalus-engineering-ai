"""Position-only IK control paired to embodiment_pilot JSONL records."""
import argparse
import json
import math

import numpy as np

from core.assembly import forward_kinematics, inverse_kinematics, joint_torques
from .arm import build_arm
from .embodiment_pilot import _digest, pilot_rows
from .startup_torque import _changed_forearm_length


def _reach_sphere(arm):
    # The shoulder rotates about the base axis. Its distance to the
    # projected center is invariant. Sum the remaining rigid offsets
    # by the triangle inequality for this serial revolute arm.
    joints = arm.ordered_joints()
    pose = forward_kinematics(arm,[0.]*arm.dof)
    root, shoulder = (pose.joint_origins[j.name] for j in joints[:2])
    axis = pose.joint_axes[joints[0].name]
    center = root + axis*np.dot(axis,shoulder-root)
    radius = math.dist(center,shoulder) + math.fsum(
        np.linalg.norm(j.origin_transform()[:3,3]) for j in joints[2:])
    return center, radius + abs(arm.tip_link().length_m+arm.tool_offset_m)


def solve_position(arm,target,seed_q,tolerance,limits,iterations,density):
    center,radius = _reach_sphere(arm)
    excess = math.dist(center,target)-radius
    q = np.asarray(seed_q,dtype=float)
    best = q.copy()
    error = math.dist(target,forward_kinematics(arm,q).tool_position())
    outside = excess > tolerance+1e-12
    used = 0
    # A deterministic bent seed also covers the straight-arm singularity.
    bent = q.copy()
    bent[2] = arm.actuated_joints()[2].clamp(q[2]+.4)
    for seed in (q,bent):
        if outside or error<=tolerance:
            break
        result = inverse_kinematics(arm,target,q0=seed,max_iterations=iterations,tolerance_m=tolerance)
        used += result.iterations
        residual = math.dist(target,forward_kinematics(arm,result.q).tool_position())
        if residual<error:
            best,error = result.q,residual
    within = arm.within_limits(best,tol=0.)
    torque = joint_torques(arm,best,density)
    margins = np.asarray(limits)-np.abs(torque)
    reached = within and error<=tolerance
    passes = reached and bool(np.all(margins>=0))
    return dict(retarget_q_rad=best.tolist(),retarget_error_m=error,
                position_tolerance_m=tolerance,within_joint_limits=bool(within),iterations_used=used,
                iterations_per_seed=iterations,outer_reach_excess_m=excess,
                position_status="reached" if reached else "outside_reach_bound" if outside else "unresolved",
                static_holding_torque_nm=torque.tolist(),output_limits_nm=list(limits),
                output_headroom_nm=margins.tolist(),torque_passes=bool(np.all(margins>=0)),success=passes)


def retarget_rows(changes=(0.,.02,-.02), tolerance=.005, limits=(10.,)*6, iterations=100):
    if not math.isfinite(tolerance) or tolerance<=0:
        raise ValueError("Tolerance must be finite and positive")
    if len(limits)!=6 or not all(math.isfinite(x) and x>0 for x in limits):
        raise ValueError("Supply six positive finite illustrative joint output torque limits")
    if type(iterations) is not int or not 1<=iterations<=1000:
        raise ValueError("Iteration budget must be between 1 and 1000 per seed")
    reference = build_arm()
    for row in pilot_rows(changes,tolerance):
        arm = _changed_forearm_length(reference,row["forearm_change_m"])
        target = row["reference_target_m"]
        yield dict(schema="daedalus.embodiment_ik.v1",pair_id=row["pair_id"],source_row_id=row["row_id"],
                   row_id=_digest(["ik.v1",row["row_id"],list(limits),iterations]),sample=row["sample"],
                   design_sha256=row["design_sha256"],joint_names=row["joint_names"],
                   forearm_change_m=row["forearm_change_m"],target_m=target,frozen_q_rad=row["q_rad"],
                   frozen_error_m=row["position_error_m"],**solve_position(arm,target,row["q_rad"],tolerance,limits,iterations,row["assumed_density_kg_m3"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forearm-change-m",type=float,nargs="+",default=[0.,.02,-.02])
    parser.add_argument("--position-tolerance-m",type=float,default=.005)
    parser.add_argument("--output-limits-nm",type=float,nargs=6,default=[10.]*6)
    parser.add_argument("--iterations-per-seed",type=int,default=100)
    args = parser.parse_args()
    try:
        for row in retarget_rows(args.forearm_change_m,args.position_tolerance_m,args.output_limits_nm,args.iterations_per_seed):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
