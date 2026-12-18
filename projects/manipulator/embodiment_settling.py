"""Paired terminal hold. Score the consecutive passing samples ending at the deadline."""
import argparse
from itertools import groupby
import json
import math

from .embodiment_demo import load_demo
from .embodiment_pilot import _digest
from .embodiment_rollout import rollout_rows


def settling_rows(policy,demo,dt=.1,hold_s=2.,speed_tolerance=.05,consecutive=3,expected_split=None,dynamic_limits=None,reference_arm=None,*,length_changes=(-.02,0.,.02),strategies=(False,True)):
    if not math.isfinite(hold_s) or hold_s<=0 or not math.isfinite(speed_tolerance) or speed_tolerance<0:
        raise ValueError("Require positive hold duration and nonnegative finite velocity tolerance")
    if type(consecutive) is not int or consecutive<1:
        raise ValueError("Require a positive count of consecutive samples")
    doc,_ = load_demo(demo,expected_split)
    end = doc["samples"][-1]["t"]
    for braking in strategies:
        rows = rollout_rows(policy,demo,dt,(4.,)*6,expected_split=expected_split,
                            accelerations=(8.,)*6,braking=braking,hold_s=hold_s,reference_arm=reference_arm,length_changes=length_changes)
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
            report = dict(schema="daedalus.settling.v1",source_run_id=run,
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
            if dynamic_limits is not None:
                from .embodiment_dynamics import assess_motion
                evaluated = list(assess_motion(states,dynamic_limits,reference_arm))
                phases = {}
                for name,sites in (("trajectory",[r for r in evaluated if r["time_s"]<=end]),
                                   ("hold",[r for r in evaluated if r["time_s"]>end])):
                    assessed = [r for r in sites if r["dynamic_passes"] is not None]
                    peak = max(assessed,key=lambda r:max(map(abs,r["dynamic_torque_nm"])),default=None)
                    phases[name] = dict(assessed=len(assessed),unassessed=len(sites)-len(assessed),
                        exceedances=sum(not r["dynamic_passes"] for r in assessed),
                        peak_abs_nm=max(map(abs,peak["dynamic_torque_nm"])) if peak else None,
                        peak_time_s=peak["time_s"] if peak else None)
                covered = all(p["assessed"]>0 for p in phases.values())
                passed = all(p["exceedances"]==0 for p in phases.values())
                report.update(row_id=_digest([report["row_id"],list(dynamic_limits),"sampled_id.v1"]),
                    dynamic_limits_nm=list(dynamic_limits),sampled_dynamics=phases,
                    sampled_torque_passes=False if not passed else True if covered else None,
                    settled_and_sampled_torque_pass=report["settled"] and covered and passed)
            if reference_arm is not None:
                report["peak_static_holding_nm"] = max(abs(t) for r in states for t in r["static_holding_torque_nm"])
            yield report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--hold-s",type=float,default=2.)
    parser.add_argument("--speed-tolerance-rad-s",type=float,default=.05)
    parser.add_argument("--consecutive",type=int,default=3)
    parser.add_argument("--dynamic-limits-nm",nargs=6,type=float)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in settling_rows(args.policy,args.demo,args.dt_s,args.hold_s,args.speed_tolerance_rad_s,args.consecutive,args.expect_split,args.dynamic_limits_nm):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
