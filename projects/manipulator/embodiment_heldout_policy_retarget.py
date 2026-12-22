"""Paired static warm-start IK for the registered held-out Cartesian demonstration."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_development_policy_budget as frozen
from .embodiment_policy import load_policy

bc = frozen.bc
DEMO_FILE = "fc71cce7663fb8fc781c04a8384a1f778f2778bff87858dd56ff9809d719fd9b"
TRAIN_FILE = "3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093"
TEACHER_FILE = "7ac513461dff3a517b90a5e7df5cb0e864dd3f0120da57359f74da84b19dbf23"


def validate_split(demo, development, training, checkpoint):
    xyz = [s["xyz"] for s in demo["samples"]]
    other = [s["xyz"] for s in development["samples"]]
    if (demo["split"]!="held_out" or development["split"]!="development" or xyz==other
            or training["content_sha256"]!=checkpoint["train_sha256"]):
        raise ValueError("Split or checkpoint linkage differs")
    for ep in training["episodes"]:
        if ep["task"]["split"]!="train" or ep["task"]["xyz_m"]==xyz:
            raise ValueError("Held-out target sequence leaks into training")


def trial(arm, demo, group, weights):
    q = list(bc.SEED)
    rows = []
    for i,s in enumerate(demo["samples"]):
        goal = s["xyz"]
        tool = forward_kinematics(arm,q).tool_position()
        action = (np.asarray(goal)-tool) @ weights
        command = tool + action
        ik = bc.solve_position(arm,command,q,.0001,[10.]*6,70,2700.)
        proposed = ik["retarget_q_rad"]
        achieved = forward_kinematics(arm,proposed).tool_position()
        error = math.dist(achieved,goal)
        rows.append(dict(sample=i,time_label_s=s["t"],pair_id=bc._digest([group,i]),seed_q_rad=q,
                         observed_tool_m=tool.tolist(),goal_m=goal,action_m=action.tolist(),command_m=command.tolist(),
                         ik=ik,candidate_fk_m=achieved.tolist(),goal_error_m=error,
                         passes=bool(ik["success"] and error<=frozen.GOAL_TOL)))
        if ik["success"]:
            q = proposed
    return dict(samples=rows,passing_sites=sum(r["passes"] for r in rows),
                all_sites_pass=all(r["passes"] for r in rows),final_accepted_q_rad=q)


def study():
    demo,demo_sha = frozen.load_demo(bc.ROOT/"embodiment-demo-v1.json","held_out")
    dev,dev_sha = frozen.load_demo(bc.ROOT/"embodiment-demo-development-v1.json","development")
    teacher,teacher_file = load_policy(bc.ROOT/bc.TEACHER)
    train=frozen.load(bc.TRAIN,TRAIN_FILE)
    checkpoint=frozen.load(bc.CHECKPOINT,frozen.CHECKPOINT_FILE)
    bc.verify(train)
    bc.verify(checkpoint)
    if (demo_sha!=DEMO_FILE or dev_sha!=frozen.DEMO_FILE or demo["demo_id"]!="bench-transfer-001"
            or teacher_file!=TEACHER_FILE or teacher["content_sha256"]!=bc.TEACHER_HASH
            or checkpoint["content_sha256"]!=bc.CHECKPOINT_SHA or train["teacher_sha256"]!=bc.TEACHER_HASH
            or train!=bc.demonstrations() or checkpoint["observation"]!=teacher["observation"]
            or checkpoint["action"]!=teacher["action"]):
        raise ValueError("Frozen policy, training provenance or demo changed")
    validate_split(demo,dev,train,checkpoint)
    group=bc._digest([demo["frame"],demo["units"],demo["samples"]])
    rows=[]
    for delta in (-.02,0.,.02):
        arm=bc._changed_forearm_length(bc.build_arm(),delta)
        design=bc._digest(arm.model_dump(mode="json"))
        policies={}
        for name,w in (("teacher",np.eye(3)*teacher["gain"]),("clone",np.array(checkpoint["weights"]))):
            policies[name]=trial(arm,demo,group,w)
        rows.append(dict(forearm_length_m=arm.link("forearm").length_m,design_sha256=design,
                         forearm_change_m=delta,joint_names=[j.name for j in arm.actuated_joints()],policies=policies))
    return dict(schema="daedalus.heldout_static_policy_retarget.v1",demo_id=demo["demo_id"],split=demo["split"],
                provenance=demo["provenance"],permitted_use=demo["permitted_use"],frame=demo["frame"],units=demo["units"],
                initial_seed_rad=list(bc.SEED),ik_tolerance_m=.0001,goal_tolerance_m=frozen.GOAL_TOL,
                iterations_per_seed=70,output_limits_nm=[10.]*6,payload_kg=0.,density_kg_m3=2700.,
                trajectory_group_id=group,demo_file_sha256=demo_sha,demo_content_sha256=demo["content_sha256"],
                development_demo_file_sha256=dev_sha,train_file_sha256=TRAIN_FILE,train_content_sha256=train["content_sha256"],
                train_task_ids=[ep["task"]["task_id"] for ep in train["episodes"]],teacher_file_sha256=teacher_file,
                teacher_content_sha256=bc.TEACHER_HASH,checkpoint_file_sha256=frozen.CHECKPOINT_FILE,
                checkpoint_content_sha256=bc.CHECKPOINT_SHA,cases=rows,
                scope="Sole registered held-out source in the v1 demo comparison, previously used in fixed-seed static "
                      "evaluations. Chosen by registry/split, not by observed outcome. One policy query per waypoint. "
                      "Each successful IK/travel/torque screen supplies the next numerical seed, even if the original "
                      "goal tolerance is missed; an unsuccessful candidate is recorded and never adopted. Timestamps "
                      "label static solves. No gain, model or target fitting, dynamic tracking, clearance or hardware claim.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
