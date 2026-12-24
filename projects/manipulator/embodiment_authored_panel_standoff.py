"""Evaluate fixed virtual panel corners before and after teacher-prepared Cartesian standoffs."""
import hashlib
import json
from itertools import product
from core.assembly import forward_kinematics

from . import embodiment_common_seed_clone_targets as prior

gate = prior.gate
TASK = dict(task_id="authored-four-corner-panel-001", family="authored_four_corner_panel",
            split="development",frame="arm_base",units="m",center_m=[.5,.15,0.],
            width_z_m=.04,height_y_m=.03,standoff_x_m=-.005,seed_q_rad=[0.,-.5,1.,0.,-.5,0.],
            provenance="Project-authored virtual panel dimensions, center, standoff and initial joint state.",
            permitted_use=["paired_kinematic_preparation_and_gated_clone_teacher_ik"])


def stations():
    x,y,z=TASK["center_m"]
    result=[]
    for sy,sz in product((-1,1),repeat=2):
        goal=[x,y+sy*TASK["height_y_m"]/2,z+sz*TASK["width_z_m"]/2]
        result.append(dict(goal_m=goal,standoff_m=[x+TASK["standoff_x_m"],*goal[1:]],
                           target_id=prior._digest([TASK["frame"],TASK["units"],goal])))
    return result


def evaluate(arm, seed, goal, gain):
    tool=forward_kinematics(arm,seed).tool_position().tolist()
    request=gate.adapter.make_request(tool,goal)
    decision=gate.gated_infer(request)
    response=decision["clone_response"]
    command=[x+gain*(g-x) for x,g in zip(tool,goal,strict=True)]
    return dict(seed_q_rad=seed,tool_m=tool,request=request,decision=decision,
                clone=prior.retarget(arm,seed,response["command_target_xyz_m"],goal) if response else None,
                teacher_command_m=command,teacher=prior.retarget(arm,seed,command,goal))


def study():
    sites=stations()
    task_sha=prior._digest([TASK,sites])
    contract=gate.adapter.contract()
    teacher,teacher_sha=gate.sim.load_policy(gate.data/gate.prior.TEACHER)
    raw=(gate.data/gate.adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.prior.TRAIN_FILE_SHA or teacher_sha!=gate.prior.TEACHER_FILE_SHA:
        raise ValueError("Changed training or teacher source")
    train=json.loads(raw)
    gate.adapter.bc.verify(train)
    train_goals={tuple(s["goal_xyz"]) for ep in train["episodes"] for s in ep["samples"]}
    train_families=sorted({ep["task"]["family"] for ep in train["episodes"]})
    if (TASK["family"] in train_families or any(tuple(s["goal_m"]) in train_goals for s in sites)
            or teacher["gain"]!=1. or teacher["action"]!=contract["protocol"]["action"]):
        raise ValueError("Task or model identity mismatch")
    cases=[]
    for name,delta in (("short",-.02),("nominal",0.),("long",.02)):
        arm=prior._changed_forearm_length(prior.build_arm(),delta)
        design=prior._digest(arm.model_dump(mode="json"))
        rows=[]
        for s in sites:
            goal, start=s["goal_m"],s["standoff_m"]
            seed=TASK["seed_q_rad"]
            before=evaluate(arm,seed,goal,teacher["gain"])
            prep=prior.retarget(arm,seed,start,start)
            ready=prep["status"]=="converged" and prep["within_limits"]
            after=evaluate(arm,prep["q_rad"],goal,teacher["gain"]) if ready else None
            pair=prior._digest([task_sha,s["target_id"]])
            rows.append(dict(pair_id=pair,row_id=prior._digest([pair,design]),**s,direct=before,
                             standoff_ik=prep,after_standoff=after))
        summary={}
        for mode in ("direct","after_standoff"):
            valid=[r[mode] for r in rows if r[mode] is not None]
            summary[mode]=dict(opportunities=len(rows),blocked_before_request=len(rows)-len(valid),
                issued=sum(r["decision"]["status"]=="issued" for r in valid),
                abstained=sum(r["decision"]["status"]!="issued" for r in valid),
                clone_goal_passes=sum(r["clone"] is not None and r["clone"]["goal_pass"] is True for r in valid),
                teacher_goal_passes=sum(r["teacher"]["goal_pass"] is True for r in valid))
        cases.append(dict(design=name,design_sha256=design,rows=rows,summary=summary))
    return dict(schema="daedalus.authored_panel_standoff.v1",task=TASK,stations=sites,task_sha256=task_sha,
                solver=prior.SETTINGS,goal_tolerance_m=prior.TASK_TOL_M,training_families=train_families,
                training_sha256=gate.prior.TRAIN_FILE_SHA,training_content_sha256=train["content_sha256"],
                contract=contract,teacher_sha256=teacher_sha,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
