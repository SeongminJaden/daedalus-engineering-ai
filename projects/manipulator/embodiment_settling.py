"""Paired terminal hold. Score the consecutive passing samples ending at the deadline."""
import argparse
from itertools import groupby
import json
import math

from .embodiment_demo import load_demo
from .embodiment_pilot import _digest
from .embodiment_rollout import rollout_rows


def settling_rows(policy,demo,dt=.1,hold_s=2.,speed_tolerance=.05,consecutive=3,expected_split=None):
    if not math.isfinite(hold_s) or hold_s<=0 or not math.isfinite(speed_tolerance) or speed_tolerance<0:
        raise ValueError("Require positive hold duration and nonnegative finite velocity tolerance")
    if type(consecutive) is not int or consecutive<1:
        raise ValueError("Require a positive count of consecutive samples")
    doc,_ = load_demo(demo,expected_split)
    end = doc["samples"][-1]["t"]
    for braking in (False,True):
        rows = rollout_rows(policy,demo,dt,(4.,)*6,expected_split=expected_split,
                            accelerations=(8.,)*6,braking=braking,hold_s=hold_s)
        for run,group in groupby(rows,key=lambda row:row["run_id"]):
            states = list(group)
            last = states[-1]
            hold = [row for row in states if row["time_s"]>end]
            streak = 0
            first = None
            for row in hold:
                meets = (row["goal_error_m"]<=row["position_tolerance_m"] and
                         max(map(abs,row["qd_rad_s"]))<=speed_tolerance and
                         row["torque_passes"] and row["interval_joint_limits_pass"])
                streak = streak+1 if meets else 0
                if streak==consecutive and first is None:
                    first = row["time_s"]-end
            complete = last["termination_reason"]=="completed"
            limits_pass = all(r["torque_passes"] and r["interval_joint_limits_pass"] for r in states)
            yield dict(schema="daedalus.settling.v1",source_run_id=run,
                       row_id=_digest([run,speed_tolerance,consecutive,"settling.v1"]),
                       pair_id=_digest([last["trajectory_group_id"],last["design_sha256"],dt,hold_s,speed_tolerance,consecutive]),
                       design_sha256=last["design_sha256"],policy_sha256=last["policy_sha256"],
                       demo_sha256=last["demo_sha256"],split=last["split"],
                       speed_limits_rad_s=last["speed_limits_rad_s"],acceleration_limits_rad_s2=last["acceleration_limits_rad_s2"],
                       forearm_change_m=last["forearm_change_m"],braking=braking,dt_s=dt,hold_s=hold_s,
                       position_tolerance_m=last["position_tolerance_m"],speed_tolerance_rad_s=speed_tolerance,
                       required_consecutive=consecutive,hold_samples=len(hold),final_streak=streak,
                       first_confirmed_after_end_s=first,final_error_m=last["goal_error_m"],
                       final_max_speed_rad_s=max(map(abs,last["qd_rad_s"])),all_limits_pass=limits_pass,
                       termination_reason=last["termination_reason"],settled=complete and limits_pass and streak>=consecutive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--hold-s",type=float,default=2.)
    parser.add_argument("--speed-tolerance-rad-s",type=float,default=.05)
    parser.add_argument("--consecutive",type=int,default=3)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in settling_rows(args.policy,args.demo,args.dt_s,args.hold_s,args.speed_tolerance_rad_s,args.consecutive,args.expect_split):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
