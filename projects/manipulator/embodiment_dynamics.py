"""Sampled rigid-link inverse dynamics using local quadratics through rollout positions."""
import argparse
from itertools import groupby
import json
import math

import numpy as np

from physics.dynamics.equations import inverse_dynamics
from .arm import build_arm
from .embodiment_pilot import _digest
from .embodiment_rollout import rollout_rows
from .startup_torque import _changed_forearm_length


def _derivatives(previous,current,following):
    """Derivatives of the unique quadratic through three samples at their middle time."""
    a = current["elapsed_step_s"]
    b = following["elapsed_step_s"]
    v_left = (np.asarray(current["q_rad"])-previous["q_rad"])/a
    v_right = (np.asarray(following["q_rad"])-current["q_rad"])/b
    return (b*v_left+a*v_right)/(a+b),2*(v_right-v_left)/(a+b)


def dynamics_rows(policy,demo,dt=.1,speeds=(1.,)*6,dynamic_limits=(10.,)*6,expected_split=None,accelerations=None,braking=False):
    samples = rollout_rows(policy,demo,dt,speeds,expected_split=expected_split,accelerations=accelerations,braking=braking)
    yield from assess_motion(samples,dynamic_limits)


def assess_motion(samples,dynamic_limits,reference_arm=None):
    """Assess the actual supplied rollout, retaining both unassessed endpoints."""
    if len(dynamic_limits)!=6 or not all(math.isfinite(x) and x>0 for x in dynamic_limits):
        raise ValueError("Supply six finite positive dynamic torque limits")
    reference = build_arm() if reference_arm is None else reference_arm
    for run,group in groupby(samples,key=lambda r:r["run_id"]):
        rows = list(group)
        arm = _changed_forearm_length(reference,rows[0]["forearm_change_m"])
        design = _digest(arm.model_dump(mode="json"))
        if any(row["design_sha256"]!=design for row in rows):
            raise ValueError("Inverse dynamics design hash differs from rollout geometry")
        for i,row in enumerate(rows):
            record = dict(schema="daedalus.sampled_inverse_dynamics.v1",source_run_id=run,source_row_id=row["row_id"],
                          row_id=_digest(["sampled_id.v1",row["row_id"],list(dynamic_limits)]),pair_id=row["pair_id"],
                          design_sha256=row["design_sha256"],demo_sha256=row["demo_sha256"],policy_sha256=row["policy_sha256"],
                          configured_dt_s=row["configured_dt_s"],speed_limits_rad_s=row["speed_limits_rad_s"],split=row["split"],
                          terminal_kinematic_success=row["terminal_success"],goal_error_m=row["goal_error_m"],
                          forearm_change_m=row["forearm_change_m"],joint_names=row["joint_names"],step=i,time_s=row["time_s"],
                          q_rad=row["q_rad"],assumed_density_kg_m3=row["assumed_density_kg_m3"],payload_kg=0.,
                          static_holding_torque_nm=row["static_holding_torque_nm"],static_passes=row["torque_passes"],
                          static_limits_nm=row["torque_limits_nm"],dynamic_limits_nm=list(dynamic_limits),
                          qd_rad_s=None,qdd_rad_s2=None,dynamic_torque_nm=None,dynamic_headroom_nm=None,
                          dynamic_passes=None,status="endpoint_unassessed")
            if row.get("velocity_strategy")=="stopping_distance":
                record["velocity_strategy"] = "stopping_distance"
            if "acceleration_limits_rad_s2" in row:
                record.update(acceleration_limits_rad_s2=row["acceleration_limits_rad_s2"],
                              termination_reason=row["termination_reason"],
                              interval_joint_limits_pass=row["interval_joint_limits_pass"])
            if 0<i<len(rows)-1:
                qd,qdd = _derivatives(rows[i-1],row,rows[i+1])
                tau = inverse_dynamics(arm,row["q_rad"],qd,qdd,row["assumed_density_kg_m3"])
                headroom = np.asarray(dynamic_limits)-abs(tau)
                record.update(qd_rad_s=qd.tolist(),qdd_rad_s2=qdd.tolist(),dynamic_torque_nm=tau.tolist(),
                              dynamic_headroom_nm=headroom.tolist(),dynamic_passes=bool(np.all(headroom>=0)),
                              status="interior_estimate")
            yield record


def summaries(records):
    """Keep the largest interior demand and retain missing endpoint counts."""
    for run, group in groupby(records, key=lambda r:r["source_run_id"]):
        rows = list(group)
        assessed = [r for r in rows if r["dynamic_passes"] is not None]
        last = rows[-1]
        peak = max(assessed, key=lambda r:max(map(abs,r["dynamic_torque_nm"])), default=None)
        extra = {}
        if "acceleration_limits_rad_s2" in last:
            extra = dict(acceleration_limits_rad_s2=last["acceleration_limits_rad_s2"],
                         termination_reason=last["termination_reason"],terminal_time_s=last["time_s"])
        yield dict(schema="daedalus.sampled_dynamics_summary.v1", source_run_id=run,**extra,
                   forearm_change_m=last["forearm_change_m"], configured_dt_s=last["configured_dt_s"],
                   speed_limits_rad_s=last["speed_limits_rad_s"], dynamic_limits_nm=last["dynamic_limits_nm"],
                   assessed=len(assessed), unassessed=len(rows)-len(assessed),
                   exceedances=sum(not r["dynamic_passes"] for r in assessed),
                   static_max_nm=max(abs(t) for r in rows for t in r["static_holding_torque_nm"]),
                   dynamic_max_nm=max(map(abs,peak["dynamic_torque_nm"])) if peak else None,
                   peak_row=peak, terminal_kinematic_success=last["terminal_kinematic_success"],
                   terminal_error_m=last["goal_error_m"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--joint-speeds-rad-s",type=float,nargs=6,default=[1.]*6)
    parser.add_argument("--braking",action="store_true")
    parser.add_argument("--joint-accelerations-rad-s2",type=float,nargs=6)
    parser.add_argument("--dynamic-limits-nm",type=float,nargs=6,default=[10.]*6)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    parser.add_argument("--summary",action="store_true")
    args = parser.parse_args()
    try:
        rows = dynamics_rows(args.policy,args.demo,args.dt_s,args.joint_speeds_rad_s,args.dynamic_limits_nm,args.expect_split,args.joint_accelerations_rad_s2,args.braking)
        for row in summaries(rows) if args.summary else rows:
            print(json.dumps(row,allow_nan=False,sort_keys=True))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
