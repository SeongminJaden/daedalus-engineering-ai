"""Training-only Cartesian teacher augmentation by the 24 proper cube rotations."""
import itertools
import json
import math

import numpy as np
from scipy.spatial import ConvexHull

from . import embodiment_shelf_clone_training as prior

PARENT_SHA = "01e70e0d0354cda557f6c5708bb063f88fa93ccfe28380dbc13a7c60d3f39f41"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-shelf-clone-rotations-v1.json")
digest = prior.bundle.digest


def rotations():
    for permutation in itertools.permutations(range(3)):
        basis = np.eye(3, dtype=int)[list(permutation)]
        for signs in itertools.product((-1, 1), repeat=3):
            matrix = basis * np.array(signs)[:, None]
            if round(np.linalg.det(matrix)) == 1:
                yield matrix


def fit_train_only():
    parent, lessons = prior.fit_train_only()
    group = list(rotations())
    rows = []
    for index, lesson in enumerate(lessons):
        tool = np.array(lesson["tool_xyz"])
        delta = np.subtract(lesson["goal_xyz"], tool)
        matrices = [np.eye(3, dtype=int)] if index < parent["original_count"] else group
        for matrix in matrices:
            dx = matrix @ delta
            rows.append(dict(parent=index, rotation=matrix.tolist(), dx=dx.tolist(),
                             goal=(tool + dx).tolist(), action=(matrix @ lesson["action_m"]).tolist(),
                             weight=1/len(matrices)))
    x = np.array([r["dx"] for r in rows])
    y = np.array([r["action"] for r in rows])
    weight = np.array([r["weight"] for r in rows])[:, None]
    ridge = parent["ridge_m2"]
    w = np.linalg.solve(x.T @ (weight*x) + ridge*np.eye(3), x.T @ (weight*y))
    # The hull vertices suffice to reproduce the gate while the row hash binds all fit data.
    hull = ConvexHull(x)
    model = dict(schema="daedalus.cube_augmented_xyz.v1", mapping=parent["mapping"],
                 observation=parent["observation"], action=parent["action"], ridge_m2=ridge,
                 weights=np.round(w,12).tolist(), support=x[hull.vertices].tolist(),
                 tolerance_m=prior.gate.EPS_M, parent_model_sha256=digest(parent),
                 parent_count=len(lessons), weighted_count=math.fsum(weight[:,0]),
                 training_count=len(rows), training_sha256=digest(rows), group_sha256=digest([m.tolist() for m in group]))
    return model, rows


def audit():
    model, rows = fit_train_only()
    saved = prior.bundle.pinned(prior.ARCHIVE, PARENT_SHA)
    entry = prior.bundle.pinned(prior.entry.ARCHIVE, prior.ENTRY_SHA)
    req = saved["request"]
    if (model["parent_model_sha256"] != saved["model_sha256"] or req != entry["entry"]["request"]
            or saved["split"] != "held_out" or saved["task_id"] != entry["source_task_id"]
            or saved["seed_q_rad"] != entry["entry"]["q_rad"]):
        raise ValueError("Evaluation or training identity mismatch")
    tool, goal = req["tool_xyz"], req["goal_xyz"]
    displacement = np.subtract(goal,tool)
    goals = entry["authored_reference"]["goals_m"]
    if any(np.max(np.abs(np.subtract(r["dx"],displacement))) <= 1e-12
           or any(np.max(np.abs(np.subtract(r["goal"],g))) <= 1e-12 for g in goals) for r in rows):
        raise ValueError("Shelf input matched a training lesson")
    adapted = prior.issue(model,tool,goal)
    target = adapted["command_target_xyz_m"]
    # Fixed training-only refusal control, twice the largest fit displacement along base X.
    outside = [2*max(math.hypot(*r["dx"]) for r in rows),0.,0.]
    return dict(schema="daedalus.shelf_clone_rotations.v1", model=model, model_sha256=digest(model),
                sources={**saved["sources"],prior.ARCHIVE.name:PARENT_SHA},
                **{k:saved[k] for k in ("task","split","task_id","design_sha256","seed_q_rad","request","baseline")},
                unrotated=saved["augmented"], rotated=adapted,
                command_to_goal_m=None if target is None else math.dist(target,goal),
                out_of_domain=dict(tool_m=[0.,0.,0.],goal_m=outside,decision=prior.issue(model,[0.,0.,0.],outside)),
                remaining_sites_queried=0, policy_execution=None)


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
