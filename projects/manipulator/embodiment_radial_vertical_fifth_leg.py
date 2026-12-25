"""Execute one fifth vertical subgoal from the verified fourth-leg terminal state."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_fourth_leg as fourth

third = fourth.third

PARENT = "bf3a141a52d6b88e2459e0b6599148a58a714bcf27ab103f6f8c63dd01b6598c"
ARCHIVE = fourth.ARCHIVE.with_name("embodiment-radial-vertical-fifth-leg-v1.json")
paths = third.paths


def audit():
    pin=paths.radial.previous.pinned
    src=pin(fourth.ARCHIVE,PARENT)
    roster=pin(paths.commission.ARCHIVE,paths.PARENT)
    model_sha=paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    run=src["result"]["run"]
    site=roster["subgoals"][4]
    if (src["result"]["status"]!="passed" or not all(run["checks"].values()) or src["deadline_tick"]!=160
            or third.prior.digest(run["trace"])!=run["trace_sha256"] or src["model_sha256"]!=third.prior.digest(model)
            or src["task"]!=roster["task"] or src["limits"]!=roster["limits"] or site["goal_m"]!=src["successors"][0]["goal_m"]
            or src["successors"][0]["status"]!="unassessed_outside_scope"
            or (src["kp"],src["kd"],src["control_hz"],src["plant_hz"],src["payload_kg"])!=(36,12,32,256,.125)):
        raise ValueError("Fourth leg, task, or frozen control lineage mismatch")
    final=run["trace"][-1]
    state={k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    donor=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(donor,(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if props["design_sha256"]!=src["design_sha256"] or (final["tick"],final["time_s"])!=(40,1.25):
        raise ValueError("Design or terminal clock mismatch")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal=site["goal_m"]
    decision=paths.radial.predict(model,tool,goal)
    result=third.execute(arm,props,state,goal,decision,roster,src)
    return dict(schema="daedalus.radial_vertical_fifth_leg.v1",sources={fourth.ARCHIVE.name:PARENT,
                paths.commission.ARCHIVE.name:paths.PARENT,paths.radial.ARCHIVE.name:model_sha},**{k:src[k] for k in
                ("task","design_sha256","model_sha256","first_trace_sha256","second_trace_sha256","third_trace_sha256","prescribed_initial_reset",
                 "limits","kp","kd","control_hz","plant_hz","payload_kg")},fourth_trace_sha256=run["trace_sha256"],handoff=state,
                request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision,source_reference_s=site["source_reference_s"],
                original_authored_time_s=site["authored_time_s"],start_tick=160,deadline_tick=200,deadline_s=6.25,result=result,
                successors=[dict(goal_m=s["goal_m"],status="unassessed_outside_scope" if result["status"]=="passed"
                                 else "blocked_by_predecessor") for s in roster["subgoals"][5:]],
                scope="Prescribed rest before leg one; achieved position, velocity and reference carried to leg five")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
