"""Discrete Cartesian policy-call budgets on the frozen inspection-stair development task."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_behavior_clone as bc
from .embodiment_demo import load_demo
from .embodiment_transfer_fixture import load

ENTRY = ("embodiment-development-posture-task-v1.json", "4c2b69c3f08e01c57e335433035687b36222ab002580b5ee86e1251eacd78da9")
CHECKPOINT_FILE = "713d6737b22be002b5be3faa1cdd6d7592b7a3b17f5fc038917d16603b9e9c1e"
DEMO_FILE = "0cbea2f36b1b6123055970db473605ea24af762bc9423aa1aab9ca5491ec0259"
GOAL_TOL = .001


def replay(arm, start, samples, weights, budget):
    if budget not in (1,2):
        raise ValueError("Expected a one- or two-call budget")
    q = start
    sites = []
    blocked = False
    for i, sample in enumerate(samples[1:], start=1):
        goal = np.array(sample["xyz"])
        calls = []
        error = None
        status = "unassessed_after_failure"
        if not blocked:
            for _ in range(budget):
                tool = forward_kinematics(arm,q).tool_position()
                action = (goal-tool) @ weights
                screen = bc.solve_position(arm,tool+action,q,.0001,[10.]*6,70,2700.)
                q = screen["retarget_q_rad"]
                achieved = forward_kinematics(arm,q).tool_position()
                error = math.dist(achieved, goal)
                calls.append(dict(observed_tool_m=tool.tolist(), action_m=action.tolist(), screen=screen,
                                  achieved_tool_m=achieved.tolist(), goal_error_m=error))
                if not screen["success"]:
                    blocked = True
                    status = "ik_travel_or_torque_failure"
                    break
                if error <= GOAL_TOL:
                    status = "passed"
                    break
                status = "budget_exhausted"
        sites.append(dict(site=i, time_label_s=sample["t"], goal_m=goal.tolist(), calls=calls,
                          final_error_m=error, status=status))
    return dict(sites=sites, passed_sites=sum(s["status"]=="passed" for s in sites),
                calls_used=sum(len(s["calls"]) for s in sites), corrections_used=sum(len(s["calls"])==2 for s in sites),
                peak_final_error_m=max((s["final_error_m"] for s in sites if s["final_error_m"] is not None), default=None))


def study():
    entries = load(*ENTRY)
    demo, demo_sha = load_demo(bc.ROOT/"embodiment-demo-development-v1.json", "development")
    if demo_sha != DEMO_FILE or "static_evaluation" not in demo["permitted_use"]:
        raise ValueError("Changed development source or permitted use")
    group = bc._digest([demo["frame"],demo["units"],demo["samples"]])
    checkpoint = load(bc.CHECKPOINT,CHECKPOINT_FILE)
    bc.verify(checkpoint)
    if checkpoint["content_sha256"] != bc.CHECKPOINT_SHA:
        raise ValueError("Changed checkpoint")
    weights = {"teacher": np.eye(3)*bc.teacher()["gain"], "clone":np.array(checkpoint["weights"])}
    cases = []
    for entry in entries["cases"]:
        row = entry["rollout"][0]
        arm = bc._changed_forearm_length(bc.build_arm(),entry["forearm_change_m"])
        if (row["design_sha256"] != bc._digest(arm.model_dump(mode="json")) or row["split"] != "development"
                or row["trajectory_group_id"] != group or row["target_m"] != demo["samples"][0]["xyz"]
                or row["demo_sha256"] != demo["content_sha256"] or row["policy_sha256"] != bc.TEACHER_HASH
                or not entry["selected_approach_passes"] or row["goal_error_m"] > GOAL_TOL):
            raise ValueError("Entry, design or goal mismatch")
        variants = {}
        for name,w in weights.items():
            one = replay(arm,row["q_rad"],demo["samples"],w,1)
            two = replay(arm,row["q_rad"],demo["samples"],w,2)
            if one["sites"][0]["calls"][0] != two["sites"][0]["calls"][0]:
                raise ValueError("Changed initial intervention prefix")
            old = bc.episode(arm,dict(xyz_m=[s["xyz"] for s in demo["samples"]]),w,initial_q=row["q_rad"],first_site=1)
            for site, original in zip(one["sites"], old["samples"], strict=True):
                if site["calls"] and (site["calls"][0]["action_m"] != original["action_m"]
                                      or site["final_error_m"] != original["goal_error_m"]):
                    raise ValueError("Changed one-call control")
            variants[name] = dict(one=one,two=two)
        cases.append(dict(forearm_length_m=arm.link("forearm").length_m, design_sha256=row["design_sha256"],
                          entry_sha256=entry["selected_candidate_sha256"], initial_q_rad=row["q_rad"], policies=variants))
    return dict(schema="daedalus.inspection_policy_budget.v1", entry_archive_sha256=ENTRY[1], demo_sha256=demo_sha,
                demo_content_sha256=demo["content_sha256"], trajectory_group_id=group, split="development",
                train_content_sha256=checkpoint["train_sha256"], checkpoint_content_sha256=bc.CHECKPOINT_SHA,
                checkpoint_file_sha256=CHECKPOINT_FILE, teacher_sha256=bc.TEACHER_HASH, cases=cases,
                scope="One previously authored development group. Frozen synthetic linear teacher and its frozen ridge clone. "
                      "At each site the second query uses achieved FK and is allowed only after a successful IK/travel/static "
                      "torque screen misses 1 mm. A missed goal carries its achieved state forward; hard failures block later sites. "
                      "Times are demo labels. Offline calls, zero payload, no physical timing, dynamics or held-out inference.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
