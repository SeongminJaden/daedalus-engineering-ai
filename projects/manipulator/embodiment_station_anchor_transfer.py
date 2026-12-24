"""Cross the station-construction arm with the evaluated arm on three fixed feature offsets."""
import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_support_informed_stations as baseline

prior = baseline.prior
gate = baseline.gate
PARENT_SHA = "857536cee822e5ccce260ef62d358721a6526997c6a5508031b9f33cfd1af9ca"
DESIGNS = (("short",-.02),("nominal",0.),("long",.02))


def anchor_tasks():
    original = baseline.station_task()
    mean = np.asarray(original["feature_mean_m"])
    displacements = [mean,(mean+original["first_feature_m"])/2,(mean+original["last_feature_m"])/2]
    tasks = {}
    for name,change in DESIGNS:
        arm = prior._changed_forearm_length(prior.build_arm(),change)
        anchor = forward_kinematics(arm,baseline.SEED).tool_position()
        coords = [(anchor+v).tolist() for v in displacements]
        tasks[name] = dict(anchor_design_sha256=prior._digest(arm.model_dump(mode="json")),
                           anchor_xyz_m=anchor.tolist(),targets_m=coords)
    if tasks["nominal"]["targets_m"] != original["targets_m"]:
        raise ValueError("Different nominal goals")
    return dict(task_id="three-design-station-anchor-cross-001",split="development",unit="m",frame="arm_base",
                provenance="Synthetic anchor translations of one frozen training-feature triplet",
                permitted_use=["paired_gated_clone_teacher_static_ik"],seed_q_rad=baseline.SEED,
                construction=original,anchors=tasks)


def study():
    task = anchor_tasks()
    task_sha = prior._digest(task)
    control = baseline.study()
    raw = (json.dumps(control,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:
        raise ValueError("Changed nominal control")
    rows = []
    cells = []
    for anchor, stations in task["anchors"].items():
        for (name,change), original in zip(DESIGNS,control["cases"],strict=True):
            arm = prior._changed_forearm_length(prior.build_arm(),change)
            design = prior._digest(arm.model_dump(mode="json"))
            if design!=original["design_sha256"]:
                raise ValueError("Changed evaluated design")
            tool = forward_kinematics(arm,baseline.SEED).tool_position().tolist()
            group = []
            for i,goal in enumerate(stations["targets_m"]):
                pair = prior._digest([task_sha,anchor,i])
                if anchor=="nominal":
                    old = original["rows"][i]
                    if old["goal_m"]!=goal or old["request"]["tool_xyz"]!=tool:
                        raise ValueError("Changed control request")
                    req, decision, clone, teacher, command = (old[k] for k in
                        ("request","gate","clone","teacher","teacher_command_m"))
                else:
                    req = gate.adapter.make_request(tool,goal)
                    decision = gate.gated_infer(req)
                    response = decision["clone_response"]
                    clone = prior.retarget(arm,baseline.SEED,response["command_target_xyz_m"],goal) if response else None
                    command = [x+(g-x) for x,g in zip(tool,goal,strict=True)]
                    teacher = prior.retarget(arm,baseline.SEED,command,goal)
                group.append(dict(anchor=anchor,design=name,station=i,pair_id=pair,row_id=prior._digest([pair,design]),
                                  design_sha256=design,goal_m=goal,request=req,gate=decision,clone=clone,
                                  teacher_command_m=command,teacher=teacher,
                                  parent_row_id=original["rows"][i]["row_id"] if anchor=="nominal" else None))
            issued = sum(r["gate"]["status"]=="issued" for r in group)
            passes = sum(r["clone"] is not None and r["clone"]["goal_pass"] is True for r in group)
            rows.extend(group)
            cells.append(dict(anchor=anchor,design=name,opportunities=len(group),issued=issued,clone_goal_passes=passes,
                              teacher_goal_passes=sum(r["teacher"]["goal_pass"] is True for r in group),
                              meets_limits=issued>=control["min_issued"] and passes>=control["min_goal_passes"]))
    return dict(schema="daedalus.station_anchor_transfer.v1",source_sha256=PARENT_SHA,task=task,task_sha256=task_sha,
                policy_contract=control["policy_contract"],teacher_file_sha256=control["teacher_file_sha256"],
                solver=control["solver"],goal_tolerance_m=control["goal_tolerance_m"],
                min_issued=control["min_issued"],min_goal_passes=control["min_goal_passes"],
                cells=cells,rows=rows,eligible_at_every_anchor=[name for name,_ in DESIGNS
                if all(c["meets_limits"] for c in cells if c["design"]==name)])


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
