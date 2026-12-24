"""Paired deterministic teacher fallback after the frozen shelf policy's explicit abstention."""
import json
from core.assembly import forward_kinematics
from . import embodiment_arch_choice_shelf_validation as shelf

SHA = "7c5c88ac5694c61749a59bf2148084856405df9d31cbc1cd88463879ef58fbad"
ARCHIVE = shelf.ARCHIVE.with_name("embodiment-shelf-abstention-supervisor-v1.json")
prior = shelf.prior
settled = shelf.transfer.settled


def choose(decision, goal):
    if decision["status"] == "issued" and decision["command_m"] is not None:
        return "frozen_policy", decision["command_m"]
    if decision["status"] == "abstained_outside_hull" and decision["command_m"] is None:
        return "deterministic_gain_one_teacher", goal.copy()
    raise ValueError("Inconsistent gate decision")


def audit():
    src=prior.source.pinned(shelf.ARCHIVE,SHA)
    model=prior.source.pinned(prior.source.ARCHIVE,prior.SHA)["model"]
    teacher=prior.source.bc.teacher()
    baseline=src["result"]
    wall=shelf.transfer.wall
    arm=wall.section_arm(prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02),(40,80,3.5))
    if (teacher["gain"]!=1 or src["adapted_sha256"]!=prior.source.bc._digest(model)
        or wall.properties(arm)!=baseline["properties"] or not baseline["released"]
        or not all(baseline["hold"]["checks"].values()) or src["limits"]!=prior.LIMITS
        or (src["control_hz"],src["plant_hz"],src["kp"],src["kd"],src["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Incompatible model, plant or handoff")
    state=baseline["hold"]["terminal"]
    measure=settled.physics.schedule.stock_evaluator(arm)
    rows=[]
    active=True
    for i,goal in enumerate(src["task"]["xyz_m"][1:]):
        row=dict(site=i+1,goal_m=goal,deadline_s=3.+i*.5,status="blocked",request=None,decision=None,
                 command_source=None,command_m=None,ik=None,run=None)
        rows.append(row)
        if not active:
            continue
        active=False
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        req=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=src["adapted_sha256"])
        decision=prior.dispatch("adapted",model,tool,goal)
        if i==0 and (decision!=baseline["sites"][0]["decision"] or req!=baseline["sites"][0]["request"]):
            raise ValueError("First policy request or gate differs from unassisted control")
        source,cmd=choose(decision,goal)
        ik=prior.source.bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        row.update(request=req,decision=decision,command_source=source,command_m=cmd,ik=ik)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            row["status"]="ik_failed"
            continue
        run=settled.phase(arm,measure,state,ik["retarget_q_rad"],goal,src["limits"],80+16*i)
        active=all(v is True for v in run["checks"].values())
        row.update(status="passed" if active else "failed",run=run)
        state=run["terminal"]
    return dict(schema="daedalus.shelf_abstention_supervisor.v1",sources={shelf.ARCHIVE.name:SHA,
                prior.source.ARCHIVE.name:prior.SHA},teacher_content_sha256=teacher["content_sha256"],
                design_sha256=baseline["properties"]["design_sha256"],initial_state=baseline["hold"]["terminal"],
                baseline_sites=baseline["sites"],sites=rows,sequence_pass=all(r["status"]=="passed" for r in rows),
                **{k:src[k] for k in ("task","source_record_id","adapted_sha256","limits","payload_kg","kp","kd","control_hz","plant_hz")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
