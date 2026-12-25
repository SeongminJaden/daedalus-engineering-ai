"""Execute only the second subgoal of vertical placement 02 from its achieved first handoff."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_placement_two as first

PARENT="71ddc80a32b15a92ebbd006161eec79a5d4758eebafe8573c90e7792d1bcff5d"
ARCHIVE=first.ARCHIVE.with_name("embodiment-radial-vertical-placement-two-second-leg-v1.json")
paths=first.paths


def audit():
    pin=paths.radial.previous.pinned
    src=pin(first.ARCHIVE,PARENT)
    composition=first.commission.composition
    plan=pin(composition.ARCHIVE,first.commission.PARENT)
    model_sha=composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    route,=[r for r in plan["rows"] if r["task"]==src["task"]]
    steps=[step for segment in route["segments"] for step in segment["steps"]]
    goal=steps[1]["request"]["goal_xyz"]
    run=src["result"]["run"]
    if (src["result"]["status"]!="passed" or not all(run["checks"].values()) or src["deadline_s"]!=1.25
            or first.third.prior.digest(run["trace"])!=run["trace_sha256"] or src["model_sha256"]!=first.third.prior.digest(model)
            or src["task"]["demo_id"]!="vertical_approach-02" or src["goal_m"]!=steps[0]["request"]["goal_xyz"]
            or src["successors"][0]!={"goal_m":goal,"status":"unassessed_outside_scope"}
            or (src["kp"],src["kd"],src["control_hz"],src["plant_hz"],src["payload_kg"])!=(36,12,32,256,.125)):
        raise ValueError("Placement, first trace, policy or clock mismatch")
    final=run["trace"][-1]
    state={k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    donor=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(donor,(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if props["design_sha256"]!=src["design_sha256"] or (final["tick"],final["time_s"])!=(40,1.25):
        raise ValueError("Incompatible design or handoff")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    decision=paths.radial.predict(model,tool,goal)
    result=first.third.execute(arm,props,state,goal,decision,dict(seed_rows=src["starts"]),src)
    return dict(schema="daedalus.radial_vertical_placement_two_second_leg.v1",sources={first.ARCHIVE.name:PARENT,
                composition.ARCHIVE.name:first.commission.PARENT,paths.radial.ARCHIVE.name:model_sha},**{k:src[k] for k in
                ("task","design_sha256","model_sha256","limits","kp","kd","control_hz","plant_hz","payload_kg","prescribed_start","achieved_commissioning")},
                first_trace_sha256=run["trace_sha256"],handoff=state,request=dict(tool_xyz=tool,goal_xyz=goal),
                decision=decision,source_reference_s=steps[1]["reference_time_s"],start_tick=40,deadline_tick=80,deadline_s=2.5,
                result=result,successors=[dict(goal_m=s["request"]["goal_xyz"],status="unassessed_outside_scope" if result["status"]=="passed"
                                              else "blocked_by_predecessor") for s in steps[2:]],
                scope="One additional leg from the first simulated handoff on placement 02")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
