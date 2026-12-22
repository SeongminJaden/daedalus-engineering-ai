"""Paired inspection-stair replays initialized at the common first Cartesian point."""
import hashlib
import json
import math
from pathlib import Path
from .embodiment_rollout import rollout_rows, build_arm, _changed_forearm_length, solve_position, SEED
from .embodiment_demo import load_demo
from .embodiment_pilot import _digest
from .embodiment_dynamics import assess_motion

DATA = Path(__file__).resolve().parents[2]/"docs/physical_ai"
PARENT = "bd6c0b41ced5f3b42f4831f34536ab4d77e5d83c9247ae6a293665e17583f2ec"


def scores(rows):
    errors = [r["goal_error_m"] for r in rows]
    return dict(start_error_m=errors[0], peak_error_m=max(errors),
                peak_step=errors.index(max(errors)), rms_error_m=math.sqrt(sum(x*x for x in errors)/len(rows)),
                within_tolerance_ticks=sum(x<=.005 for x in errors),
                full_sampled_path_passes=rows[-1]["terminal_success"] and rows[-1]["all_goals_so_far"],
                terminal_passes=rows[-1]["terminal_success"], terminal_error_m=errors[-1])


def study():
    demo = DATA/"embodiment-demo-development-v1.json"
    policy = DATA/"embodiment-policy-v1.json"
    doc,_ = load_demo(demo,"development")
    target = doc["samples"][0]["xyz"]
    raw = (DATA/"embodiment-development-rollout-v1.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Unmatched baseline archive")
    controls = [json.loads(line) for line in raw.splitlines()]
    cases = []
    for delta in (-.02,0.,.02):
        arm = _changed_forearm_length(build_arm(),delta)
        ik = solve_position(arm,target,SEED,1e-6,(10.,)*6,100,2700.)
        case = dict(forearm_change_m=delta,initial_ik=ik,status="initialization_failed")
        cases.append(case)
        if not ik["success"]:
            continue
        rows = list(rollout_rows(policy,demo,.05,expected_split="development",accelerations=(8.,)*6,
                                 length_changes=(delta,),initial_q_rad=ik["retarget_q_rad"]))
        baseline = [r for r in controls if r["forearm_change_m"]==delta]
        keys = ("target_m","time_s","policy_sha256","demo_sha256","design_sha256","pair_id")
        if any(any(a[k]!=b[k] for k in keys) for a,b in zip(rows,baseline)):
            raise ValueError("Unmatched replay inputs")
        case.update(status=rows[-1]["termination_reason"],baseline=scores(baseline),aligned=scores(rows),
                    rollout=rows,dynamics=list(assess_motion(rows,(10.,)*6)))
    result = dict(schema="daedalus.development_aligned.v1",baseline_file_sha256=PARENT,target_base_m=target,cases=cases,
                  scope="IK initializes the position within 1 micrometre, with zero joint velocity. No approach, tool orientation, collision or elasticity assessed. Path verdict covers only sampled ticks. Interior unloaded dynamics estimated from the kinematic trace.")
    return dict(result,content_sha256=_digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
