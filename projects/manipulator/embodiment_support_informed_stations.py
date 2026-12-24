"""Shared Cartesian stations selected from training-feature geometry before gated inference."""
import argparse
import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics

from . import embodiment_common_seed_clone_targets as prior

gate = prior.gate
SEED = [.1,-.7,1.1,0.,-.35,0.]
FAMILY = "nominal_support_centroid_stations"


def station_task():
    """Use training features only; endpoint and policy evaluations occur after this returns."""
    raw = (gate.data/gate.adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.prior.TRAIN_FILE_SHA:
        raise ValueError("Training file hash mismatch")
    train = json.loads(raw)
    gate.adapter.bc.verify(train)
    episodes = train["episodes"]
    families = sorted({e["task"]["family"] for e in episodes})
    if FAMILY in families or any(e["task"]["split"]!="train" for e in episodes):
        raise ValueError("Unexpected training roster")
    samples = [s for e in episodes for s in e["samples"]]
    features = np.unique([np.subtract(s["goal_xyz"],s["tool_xyz"]) for s in samples],axis=0)
    centroid = features.mean(axis=0)
    displacements = [centroid, (centroid+features[0])/2, (centroid+features[-1])/2]
    nominal = prior.build_arm()
    anchor = forward_kinematics(nominal,SEED).tool_position()
    goals = [(anchor+v).tolist() for v in displacements]
    if len({tuple(p) for p in goals})!=3 or {tuple(p) for p in goals} & {tuple(s["goal_xyz"]) for s in samples}:
        raise ValueError("Expected distinct Cartesian goals separate from training sites")
    return dict(task_id="common-seed-support-informed-stations-001",family=FAMILY,split="development",
                provenance="Project-authored deterministic stations conditioned on training displacements",
                permitted_use=["paired_gated_clone_teacher_static_ik"],seed_q_rad=SEED,frame="arm_base",unit="m",
                nominal_anchor_m=anchor.tolist(),anchor_design_sha256=prior._digest(nominal.model_dump(mode="json")),
                rule="unique lexicographically sorted XYZ displacement vectors; mean, half to first, half to last",
                training_families=families,training_file_sha256=gate.prior.TRAIN_FILE_SHA,
                training_content_sha256=train["content_sha256"],feature_count=len(features),
                features_sha256=prior._digest(features.tolist()),feature_mean_m=centroid.tolist(),
                first_feature_m=features[0].tolist(),last_feature_m=features[-1].tolist(),targets_m=goals)


def study(min_issued=2,min_goal_passes=2):
    if any(type(x)!=int or not 1<=x<=3 for x in (min_issued,min_goal_passes)):
        raise ValueError("Counts must be integers between one and three")
    task = station_task()
    task_sha = prior._digest(task)
    spec = gate.adapter.contract()
    teacher, teacher_hash = gate.sim.load_policy(gate.data/gate.prior.TEACHER)
    if teacher_hash!=gate.prior.TEACHER_FILE_SHA or teacher["gain"]!=1. or teacher["action"]!=spec["protocol"]["action"]:
        raise ValueError("Invalid paired teacher")
    cases = []
    for name, change in (("short",-.02),("nominal",0.),("long",.02)):
        arm = prior._changed_forearm_length(prior.build_arm(),change)
        design = prior._digest(arm.model_dump(mode="json"))
        tool = forward_kinematics(arm,SEED).tool_position().tolist()
        rows = []
        for i,goal in enumerate(task["targets_m"]):
            pair = prior._digest([task_sha,i,SEED])
            req = gate.adapter.make_request(tool,goal)
            decision = gate.gated_infer(req)
            response = decision["clone_response"]
            clone = prior.retarget(arm,SEED,response["command_target_xyz_m"],goal) if response is not None else None
            teacher_command = [x+teacher["gain"]*(g-x) for x,g in zip(tool,goal,strict=True)]
            rows.append(dict(pair_id=pair,row_id=prior._digest([pair,design]),goal_m=goal,
                request=req,gate=decision,clone=clone,teacher_command_m=teacher_command,
                teacher=prior.retarget(arm,SEED,teacher_command,goal)))
        issued = sum(r["gate"]["status"]=="issued" for r in rows)
        passed = sum(r["clone"] is not None and r["clone"]["goal_pass"] is True for r in rows)
        cases.append(dict(design=name,design_sha256=design,seed_q_rad=SEED,observed_tool_m=tool,
            rows=rows,requests=len(rows),issued=issued,clone_goal_passes=passed,
            teacher_goal_passes=sum(r["teacher"]["goal_pass"] is True for r in rows),
            meets_declared_limits=issued>=min_issued and passed>=min_goal_passes))
    return dict(schema="daedalus.support_informed_stations.v1",task=task,task_sha256=task_sha,
                policy_contract=spec,teacher_file_sha256=teacher_hash,solver=prior.SETTINGS,
                goal_tolerance_m=prior.TASK_TOL_M,min_issued=min_issued,min_goal_passes=min_goal_passes,
                cases=cases,eligible_designs=[c["design"] for c in cases if c["meets_declared_limits"]])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-issued",type=int,default=2)
    parser.add_argument("--min-goal-passes",type=int,default=2)
    print(json.dumps(study(**vars(parser.parse_args())),sort_keys=True,indent=2,allow_nan=False))
