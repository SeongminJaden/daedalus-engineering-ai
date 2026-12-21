"""PAI-4 v1. Fit a Cartesian displacement policy and evaluate paired kinematic episodes."""
import argparse
import json
import math

import numpy as np

from core.assembly import forward_kinematics
from .arm import build_arm
from .embodiment_cartesian import SEED
from .embodiment_ik import solve_position
from .embodiment_pilot import _digest
from .embodiment_policy import ACTION, OBSERVATION, load_policy
from .embodiment_transfer_fixture import ROOT
from .startup_torque import _changed_forearm_length

TRAIN = "embodiment-behavior-clone-train-v1.json"
CHECKPOINT = "embodiment-behavior-clone-checkpoint-v1.json"
TEACHER = "embodiment-policy-v1.json"
# Original time-ordered offsets in millimetres; each entire family and both
# translated instances stay in one split. Fixed before fitting or evaluation.
FAMILIES = {
    "train": {"terrace": [(0,0,0),(12,0,0),(12,8,0),(12,8,10)],
              "dogleg": [(0,0,0),(-8,5,10),(4,-7,15),(13,3,18)]},
    "development": {"diagonal_sweep": [(0,0,0),(4,6,-5),(8,12,-10),(12,18,-15)]},
    "held_out": {"arch": [(0,0,0),(5,6,9),(10,6,16),(15,0,21)]},
}
ORIGINS = [(450,180,20), (475,200,40)]
DT = 0.5
RIDGE = 1e-6  # m², fixed before scoring, no intercept
TEACHER_HASH = "b978d11f46b4c9ac612d27e1dcc55cfbf9526c06f395dc269b63e7c4d9b59306"


def seal(doc):
    return dict(doc, content_sha256=_digest(doc))


def verify(doc):
    if _digest({k: v for k, v in doc.items() if k != "content_sha256"}) != doc.get("content_sha256"):
        raise ValueError("Content digest mismatch")


def tasks(split):
    for family, offsets in FAMILIES[split].items():
        for origin in ORIGINS:
            xyz = [[(a+b)/1000 for a,b in zip(origin, offset)] for offset in offsets]
            yield dict(family=family, split=split, xyz_m=xyz, task_id=_digest([family, xyz]))


def teacher():
    policy, _ = load_policy(ROOT / TEACHER)
    if policy["content_sha256"] != TEACHER_HASH:
        raise ValueError("Unexpected synthetic controller")
    return policy


def demonstrations():
    gain = teacher()["gain"]
    episodes = []
    for task in tasks("train"):
        sites = task["xyz_m"]
        samples = []
        for i, (here, goal) in enumerate(zip(sites, sites[1:])):
            samples.append(dict(time_s=i*DT, tool_xyz=here, goal_xyz=goal,
                                action_m=[gain*(g-x) for g,x in zip(goal, here)]))
        episodes.append(dict(task=task, samples=samples))
    return seal(dict(schema="daedalus.bc_train.v1", observation=OBSERVATION, action=ACTION,
                     provenance="Original synthetic ideal Cartesian point trajectories, authored for this baseline.",
                     permitted_use=["synthetic_training", "reproducibility"], dt_s=DT,
                     teacher_sha256=TEACHER_HASH, episodes=episodes))


def fit(dataset):
    verify(dataset)
    if dataset != demonstrations():
        raise ValueError("Training requires the original training-only episodes")
    samples = [s for ep in dataset["episodes"] for s in ep["samples"]]
    x = np.array([np.subtract(s["goal_xyz"], s["tool_xyz"]) for s in samples])
    y = np.array([s["action_m"] for s in samples])
    if np.linalg.matrix_rank(x) != 3:
        raise ValueError("Training does not excite all three axes")
    w = np.linalg.solve(x.T @ x + RIDGE*np.eye(3), x.T @ y)
    return seal(dict(schema="daedalus.bc_checkpoint.v1", observation=OBSERVATION, action=ACTION,
                     mapping="(goal_xyz - tool_xyz) @ weights", weights=np.round(w,12).tolist(),
                     fit="fixed ridge regression without intercept; coefficients rounded to 12 decimals",
                     ridge_m2=RIDGE, training_samples=len(samples), train_sha256=dataset["content_sha256"]))


def episode(arm, task, weights, *, initial_q=SEED, first_site=0, observe=None):
    q = initial_q
    scores = []
    for i, goal in enumerate(task["xyz_m"][first_site:], start=first_site):
        tool = forward_kinematics(arm,q).tool_position()
        error = np.subtract(goal, tool)
        action = error @ weights
        screen = solve_position(arm, tool+action, q, .0001, [10.]*6, 70, 2700.)
        q = screen["retarget_q_rad"]
        achieved = forward_kinematics(arm,q).tool_position()
        miss = math.dist(goal, achieved)
        if observe is not None:
            observe(i, tool, goal, action, q, achieved)
        scores.append(dict(time_s=i*DT, goal_error_m=miss, action_m=action.tolist(),
                           static_torque_pass=screen["torque_passes"], within_limits=screen["within_joint_limits"],
                           ik_status=screen["position_status"], passes=screen["success"] and miss <= .001))
    return dict(success=all(s["passes"] for s in scores), goal_rms_m=math.sqrt(
        sum(s["goal_error_m"]**2 for s in scores)/len(scores)), samples=scores)


def evaluate(checkpoint, training):
    verify(checkpoint)
    verify(training)
    if checkpoint["content_sha256"] != CHECKPOINT_SHA or training["content_sha256"] != checkpoint["train_sha256"]:
        raise ValueError("Expected frozen checkpoint and its linked demonstrations")
    gain = teacher()["gain"]
    reference = build_arm()
    models = [(delta, _changed_forearm_length(reference,delta)) for delta in (0., -.02)]
    rows = []
    for split in ("development","held_out"):
        for task in tasks(split):
            for change, arm in models:
                design_id = _digest(arm.model_dump(mode="json"))
                rows.append(dict(task=task, forearm_change_m=change, design_sha256=design_id,
                                 pair_id=_digest([task["task_id"], design_id, SEED]),
                                 teacher=episode(arm,task,np.eye(3)*gain),
                                 learned=episode(arm,task,checkpoint["weights"])))
    return seal(dict(schema="daedalus.bc_evaluation.v1", checkpoint_sha256=CHECKPOINT_SHA,
                     train_sha256=training["content_sha256"], teacher_sha256=TEACHER_HASH,
                     family_splits={s:list(fs) for s,fs in FAMILIES.items()},
                     initial_joint_rad=SEED, dt_s=DT, ik_tolerance_m=.0001, goal_tolerance_m=.001,
                     density_kg_m3=2700., payload_kg=0., output_limits_nm=[10.]*6, rows=rows,
                     scope="Each policy starts from the same joint seed and follows its own warm-started IK "
                     "states through four goal sites. All sites must pass static torque, joint travel, IK "
                     "and goal bounds. Times index discrete kinematic targets. Contact, dynamics and hardware "
                     "performance are unassessed. Training imitates a linear synthetic teacher."))


CHECKPOINT_SHA = "b2993337b405b4e60817b80761884467a784035b2365f44dc3e02164b051ff50"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("demonstrations", "fit", "evaluate"))
    mode = parser.parse_args().mode
    if mode == "demonstrations":
        result = demonstrations()
    else:
        data = json.loads((ROOT / TRAIN).read_text())
        result = fit(data) if mode == "fit" else evaluate(json.loads((ROOT / CHECKPOINT).read_text()), data)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
