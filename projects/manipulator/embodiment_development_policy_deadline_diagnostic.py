"""Decompose frozen waypoint misses and score adjacent observed times against the same goal."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_development_policy_loaded_replay as replay

SOURCE = ("embodiment-development-policy-loaded-replay-v1.json",
          "8e1b1960e6ffd7da22d5e5d64acf2582fcb32857753562b2d99cffa20bee5a61")


def window(by_tick, tick, goal, horizon):
    rows = []
    for offset in (-1,0,1):
        at = tick + offset
        observed = by_tick.get(at)
        err = math.dist(observed["tool_m"],goal) if observed is not None else None
        rows.append(dict(offset_ticks=offset,error_m=err,passes=None if err is None else err<=replay.GOAL_TOL,
                         status="observed" if observed is not None else "outside_schedule" if at<0 or at>horizon else "unobserved"))
    return rows


def diagnose(trial, deadlines, reference, goals):
    by_tick = {r["tick"]:r for r in trial["rows"]}
    result = []
    for i,(tick,ref,goal,source) in enumerate(zip(deadlines,reference,goals,trial["deadlines"],strict=True)):
        if tick!=source["tick"] or goal!=source["goal_m"]:
            raise ValueError("Changed deadline or Cartesian target")
        ref = np.asarray(ref)
        planned = ref-goal
        actual = by_tick.get(tick)
        clock = window(by_tick,tick,goal,deadlines[-1])
        row = dict(site=i,tick=tick,time_s=tick/replay.CLOCK,reference_minus_goal_m=planned.tolist(),
                   exact_reference_error_m=math.dist(ref,goal),exact_reference_passes=math.dist(ref,goal)<=replay.GOAL_TOL,
                   observed_window=clock, tracking=None)
        if actual is not None:
            tool = np.asarray(actual["tool_m"])
            tracked = tool-ref
            total = tool-goal
            mag = float(np.linalg.norm(tracked))
            if (not np.allclose(planned+tracked,total,rtol=0,atol=1e-14)
                    or abs(mag-actual["reference_error_m"])>1e-12 or source["error_m"] is None
                    or abs(np.linalg.norm(total)-source["error_m"])>1e-12
                    or clock[1]["passes"]!=source["passes"]):
                raise ValueError("Signed decomposition differs from original verdict or reference")
            row["tracking"] = dict(tool_minus_reference_m=tracked.tolist(),tool_minus_goal_m=total.tolist(),
                                   tracking_error_m=mag,actual_error_m=source["error_m"],actual_passes=source["passes"],
                                   prior_clipped_commands=sum(bool(r["command"]["clipped_joints"]) for r in trial["rows"]
                                                              if r["tick"]<tick and r["command"] is not None))
        elif source["error_m"] is not None:
            raise ValueError("Missing observed state")
        result.append(row)
    return result


def study():
    budget = replay.budget
    loaded = budget.load(*SOURCE)
    motion = budget.load(*replay.SOURCE)
    demo,sha = budget.load_demo(budget.bc.ROOT/"embodiment-demo-development-v1.json","development")
    if (loaded["source_sha256"]!=replay.SOURCE[1] or sha!=loaded["demo_sha256"] or sha!=motion["demo_sha256"]
            or loaded["control_hz"]!=replay.CLOCK):
        raise ValueError("Unverified trajectory or timing")
    goals = [s["xyz"] for s in demo["samples"]]
    ticks = loaded["deadline_ticks"]
    if [tick/replay.CLOCK for tick in ticks]!=[s["t"] for s in demo["samples"]]:
        raise ValueError("Knot clock differs from demo")
    entries = budget.load(*budget.ENTRY)
    cases = []
    for case in loaded["cases"]:
        prior, = [r for r in motion["results"] if (r["policy"],r["design_sha256"])==(case["policy"],case["design_sha256"])]
        entry, = [r for r in entries["cases"] if r["rollout"][0]["design_sha256"]==case["design_sha256"]]
        arm = budget.bc._changed_forearm_length(budget.bc.build_arm(),entry["forearm_change_m"])
        samples = [s for s in prior["samples"] if s["index"]==0]+[prior["samples"][-1]]
        knots = [s["q_rad"] for s in samples]
        if (budget.bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"]
                or budget.bc._digest(knots)!=case["knots_sha256"]
                or any(abs(s["time_s"]-t/replay.CLOCK)>1e-12 for s,t in zip(samples,ticks,strict=True))):
            raise ValueError("Unverified knots or clock")
        references = [forward_kinematics(arm,q).tool_position() for q in knots]
        runs = [dict(plant_hz=r["plant_hz"],sites=diagnose(r,ticks,references,goals)) for r in case["runs"]]
        cases.append(dict(design_sha256=case["design_sha256"],policy=case["policy"],knots_sha256=case["knots_sha256"],
                          forearm_length_m=case["forearm_length_m"],runs=runs))
    return dict(schema="daedalus.inspection_policy_deadline_diagnostic.v1",source_sha256=SOURCE[1],
                motion_sha256=replay.SOURCE[1],demo_sha256=sha,split=loaded["split"],trajectory_group_id=loaded["trajectory_group_id"],
                checkpoint_sha256=loaded["checkpoint_sha256"],teacher_sha256=loaded["teacher_sha256"],
                goal_tolerance_m=replay.GOAL_TOL,control_hz=replay.CLOCK,cases=cases,
                scope="Offline scoring of the same eight archived rigid feedback trajectories. Ideal tracking "
                      "substitutes prescribed FK at the exact deadline. Adjacent samples reuse the original goal "
                      "without moving the simulated controller clock; no intersample crossing or cause of tracking "
                      "lag can be inferred. Terminal +1 tick and initial -1 tick are outside the archive.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
