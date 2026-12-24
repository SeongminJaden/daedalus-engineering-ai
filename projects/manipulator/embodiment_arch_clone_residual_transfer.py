"""Fit a rotation-equivariant synthetic teacher residual on original training families alone."""
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_demo_clone_gate as gate
from .embodiment_sequential_policy_bundle import pinned
from .embodiment_shelf_clone_rotations import rotations

bc=gate.adapter.bc
EVALUATION=gate.data/"embodiment-behavior-clone-evaluation-v1.json"
EVAL_SHA="4d93743a00d9bc6a64049b1a864b30c552030d9326f1cd3a6658a5563be43809"
ARCHIVE=EVALUATION.with_name("embodiment-arch-clone-residual-transfer-v1.json")


def fit():
    train=pinned(gate.data/bc.TRAIN,gate.prior.TRAIN_FILE_SHA)
    if train!=bc.demonstrations() or "synthetic_training" not in train["permitted_use"]:
        raise ValueError("Unexpected training records or permissions")
    contract=gate.adapter.contract()
    w0=np.array(contract["weights"])
    examples=[]
    group=list(rotations())
    for ep in train["episodes"]:
        if ep["task"]["split"]!="train":
            raise ValueError("Invalid training family")
        for row in ep["samples"]:
            delta=np.subtract(row["goal_xyz"],row["tool_xyz"])
            for rotation in group:
                examples.append(dict(parent=bc._digest(row),family=ep["task"]["family"],
                                     input_m=(rotation@delta).tolist(),label_m=(rotation@row["action_m"]).tolist()))
    x=np.array([r["input_m"] for r in examples])
    y=np.array([r["label_m"] for r in examples])
    # Equal total weight per original record; penalize change from the frozen weights.
    residual=np.linalg.solve(x.T@x/len(group)+bc.RIDGE*np.eye(3),x.T@(y-x@w0)/len(group))
    return dict(schema="daedalus.arch_train_residual.v1",ridge_m2=bc.RIDGE,parent_checkpoint_sha256=contract["checkpoint_sha256"],
                parent_weights_sha256=contract["weights_sha256"],train_sha256=train["content_sha256"],
                train_file_sha256=gate.prior.TRAIN_FILE_SHA,teacher_sha256=train["teacher_sha256"],
                family_ids=sorted({ep["task"]["task_id"] for ep in train["episodes"]}),
                training_families=sorted({r["family"] for r in examples}),training_count=len(examples),
                weight_per_example=1/len(group),examples_sha256=bc._digest(examples),weights=np.round(w0+residual,12).tolist(),
                support=x[ConvexHull(x).vertices].tolist()),x


def audit():
    model,x=fit()
    data=pinned(EVALUATION,EVAL_SHA)
    bc.verify(data)
    if (data["checkpoint_sha256"]!=model["parent_checkpoint_sha256"] or data["train_sha256"]!=model["train_sha256"]
            or data["teacher_sha256"]!=model["teacher_sha256"] or data["family_splits"]["held_out"]!=["arch"]):
        raise ValueError("Registered evaluation does not match training lineage")
    tasks={}
    for r in data["rows"]:
        task=r["task"]
        if task["split"]=="held_out":
            key=task["task_id"]
            if (task["family"]!="arch" or bc._digest([task["family"],task["xyz_m"]])!=key or key in model["family_ids"]
                    or key in tasks and tasks[key]!=task):
                raise ValueError("Conflicting evaluation family or task")
            tasks[key]=task
    if list(tasks.values())!=list(bc.tasks("held_out")):
        raise ValueError("Missing registered arch origin")
    planes=ConvexHull(model["support"]).equations
    samples=[]
    for key,task in tasks.items():
        for i,(tool,goal) in enumerate(zip(task["xyz_m"],task["xyz_m"][1:])):
            d=np.subtract(goal,tool)
            if np.any(np.max(np.abs(x-d),axis=1)<1e-12):
                raise ValueError("Evaluation displacement duplicates an augmented training example")
            req=gate.adapter.make_request(tool,goal)
            baseline=gate.gated_infer(req)
            distance=float(max(planes[:,:3]@d+planes[:,3]))
            pred=(tool+d@np.array(model["weights"])).tolist() if distance<=gate.EPS_M else None
            cmd=baseline["clone_response"]
            samples.append(dict(task_id=key,origin_m=task["xyz_m"][0],transition=i,request=req,displacement_m=d.tolist(),
                        baseline=baseline,baseline_error_m=math.dist(cmd["command_target_xyz_m"],goal) if cmd else None,
                        adapted=dict(distance_m=distance,command_m=pred,status="issued" if pred is not None else "abstained_outside_hull",
                                     error_m=math.dist(pred,goal) if pred is not None else None)))
    return dict(schema="daedalus.arch_clone_residual_transfer.v1",evaluation_file_sha256=EVAL_SHA,
                checkpoint_file_sha256=gate.adapter.CHECKPOINT_FILE_SHA,model=model,model_sha256=bc._digest(model),
                split="held_out",family="arch",support_tolerance_m=gate.EPS_M,rows=samples,rollout=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
