"""Fit two portable local interpolators on synthetic training demonstrations and score archived requests."""
import hashlib
from itertools import permutations, product
import json
import math

import numpy as np
from scipy.spatial import Delaunay

from . import embodiment_section_split_decision as dataset

ARCHIVE = dataset.DATA_PATH.with_name("embodiment-shim-demo-interpolator-v1.json")
TRAIN = ARCHIVE.with_name("embodiment-behavior-clone-train-v1.json")
TRAIN_SHA = "3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093"
TOL = 1.e-10  # dimensionless barycentric-coordinate roundoff
FAMILIES = {"terrace","dogleg"}


def load_train():
    raw=TRAIN.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=TRAIN_SHA:
        raise ValueError("Training archive digest mismatch")
    return json.loads(raw)


def rotations(augment):
    if not augment:
        return [np.eye(3)]
    result=[]
    for perm in permutations(range(3)):
        for signs in product((-1,1),repeat=3):
            matrix=np.eye(3)[list(perm)]*np.array(signs)[:,None]
            if round(np.linalg.det(matrix))==1:
                result.append(matrix)
    return result


def fit(train,augment):
    if ("synthetic_training" not in train["permitted_use"]
            or dataset.digest({k:v for k,v in train.items() if k!="content_sha256"})!=train["content_sha256"]):
        raise ValueError("Training integrity or permission mismatch")
    prototypes={}
    families=set()
    for episode in train["episodes"]:
        task=episode["task"]
        if task["split"]!="train" or task["family"] not in FAMILIES:
            raise ValueError("Unexpected training split or family")
        families.add(task["family"])
        for sample in episode["samples"]:
            displacement=np.subtract(sample["goal_xyz"],sample["tool_xyz"])
            for rotation in rotations(augment):
                x=tuple(np.round(rotation@displacement,12))
                y=np.round(rotation@sample["action_m"],12).tolist()
                if x in prototypes and prototypes[x]!=y:
                    raise ValueError("Conflicting labels on a displacement")
                prototypes[x]=y
    if families!=FAMILIES:
        raise ValueError("Incomplete training roster")
    points=sorted(prototypes)
    cells=[]
    for simplex in Delaunay(points).simplices:
        indices=sorted(int(i) for i in simplex)
        vertices=np.asarray([points[i] for i in indices])
        if np.linalg.matrix_rank(vertices[1:]-vertices[0])==3:
            cells.append(indices)
    body=dict(schema="daedalus.demo_simplex_policy.v1",training_sha256=train["content_sha256"],
              source_file_sha256=TRAIN_SHA,teacher_sha256=train["teacher_sha256"],
              families=sorted(families),task_ids=sorted(e["task"]["task_id"] for e in train["episodes"]),
              observations_m=[list(p) for p in points],actions_m=[prototypes[p] for p in points],
              cells=sorted(cells),rotation_count=len(rotations(augment)),barycentric_tolerance=TOL)
    return dict(body=body,sha256=dataset.digest(body))


def infer(model,tool,goal):
    b=model["body"]
    if dataset.digest(b)!=model["sha256"]:
        raise ValueError("Model digest mismatch")
    x=np.subtract(goal,tool)
    points=np.asarray(b["observations_m"])
    nearest=float(np.min(np.linalg.norm(points-x,axis=1)))
    for indices in b["cells"]:
        v=points[indices]
        w=np.linalg.solve((v[1:]-v[0]).T,x-v[0])
        weights=np.r_[1-sum(w),w]
        if np.min(weights)>=-b["barycentric_tolerance"]:
            y=weights@np.asarray(b["actions_m"])[indices]
            command=(tool+y).tolist()
            return dict(status="issued",command_m=command,goal_error_m=math.dist(command,goal),
                        simplex=indices,weights=weights.tolist(),nearest_prototype_m=nearest)
    return dict(status="abstained_outside_training_hull",command_m=None,goal_error_m=None,
                simplex=None,weights=None,nearest_prototype_m=nearest)


def audit():
    train=load_train()
    models={name:fit(train,aug) for name,aug in [("original",False),("rotated",True)]}
    model_seal=dataset.digest({k:m["sha256"] for k,m in models.items()})
    data=dataset.inputs(dataset.DATA_PATH)
    rows=[r for r in data["episodes"] if r["fixture"]=="shim_carrier" and r["role"]=="prospective_transfer"]
    if len(rows)!=2:
        raise ValueError("Missing held-out fixture group")
    results=[]
    train_goals=np.array([s["goal_xyz"] for e in train["episodes"] for s in e["samples"]])
    for row in rows:
        if row["marks"] is None:
            results.append(dict(episode_id=row["episode_id"],wall_mm=row["wall_mm"],marks=None))
            continue
        marks=[]
        for mark in row["marks"]:
            req=mark["request"]
            if req is None:
                marks.append(dict(index=mark["index"],request=None,predictions=None))
                continue
            tool,goal=req["tool_xyz"],req["goal_xyz"]
            pred={k:infer(m,tool,goal) for k,m in models.items()}
            separation=float(np.min(np.linalg.norm(train_goals-goal,axis=1)))
            if separation<=1e-10 or min(r["nearest_prototype_m"] for r in pred.values())<=1e-10:
                raise ValueError("Evaluation target or displacement duplicates training")
            action=mark["policy"]
            marks.append(dict(index=mark["index"],request=req,training_goal_separation_m=separation,
                              deployed_policy=action,deployed_error_m=math.dist(action["command_m"],goal) if action and action["command_m"] else None,
                              observed_trace_sha256=mark["trace_sha256"],predictions=pred))
        results.append(dict(episode_id=row["episode_id"],wall_mm=row["wall_mm"],marks=marks))
    return dict(schema="daedalus.shim_demo_interpolator.v1",models=models,model_seal_sha256=model_seal,
                paired_dataset_sha256=dataset.DATA_SHA,observed_policy_sha256=data["policy_sha256"],
                fixture="shim_carrier",split="whole evaluation family excluded from fitting; previously evaluated geometry",
                results=results,adapter_tracking=None)

if __name__=="__main__":
    print(dataset.encoded(audit()),end="")
