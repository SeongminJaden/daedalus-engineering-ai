"""Execute the final vertical subgoal from the verified fifth-leg terminal state."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_fifth_leg as fifth

third = fifth.third

PARENT = "3b3ccba29c7c5f437df23beef178cc8b9e850fbf10172695ae71db15e084bec9"
ARCHIVE = fifth.ARCHIVE.with_name("embodiment-radial-vertical-sixth-leg-v1.json")
paths = third.paths


def audit():
    pin=paths.radial.previous.pinned
    src=pin(fifth.ARCHIVE,PARENT)
    roster=pin(paths.commission.ARCHIVE,paths.PARENT)
    model_sha=paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    run=src["result"]["run"]
    site=roster["subgoals"][5]
    if (src["result"]["status"]!="passed" or not all(run["checks"].values()) or src["deadline_tick"]!=200
            or third.prior.digest(run["trace"])!=run["trace_sha256"] or src["model_sha256"]!=third.prior.digest(model)
            or src["task"]!=roster["task"] or src["limits"]!=roster["limits"] or site["goal_m"]!=src["successors"][0]["goal_m"]
            or src["successors"][0]["status"]!="unassessed_outside_scope"
            or (src["kp"],src["kd"],src["control_hz"],src["plant_hz"],src["payload_kg"])!=(36,12,32,256,.125)):
        raise ValueError("Fifth leg, task, or frozen control lineage mismatch")
    final=run["trace"][-1]
    state={k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    donor=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(donor,(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if props["design_sha256"]!=src["design_sha256"] or (final["tick"],final["time_s"])!=(40,1.25):
        raise ValueError("Design or terminal clock mismatch")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    preflight=paths.commission.composition.preflight
    demo_id=roster["task"]["demo_id"]
    demo=pin(preflight.tasks.MANIFEST.with_name(demo_id+".json"),preflight.FILES[demo_id])
    if (len(roster["subgoals"])!=6 or len(src["successors"])!=1 or
            demo["samples"][-1]!={"xyz":site["goal_m"],"t":site["source_reference_s"]}):
        raise ValueError("Final registered waypoint mismatch")
    goal=site["goal_m"]
    decision=paths.radial.predict(model,tool,goal)
    result=third.execute(arm,props,state,goal,decision,roster,src)
    return dict(schema="daedalus.radial_vertical_sixth_leg.v1",sources={fifth.ARCHIVE.name:PARENT,demo_id+".json":preflight.FILES[demo_id],
                paths.commission.ARCHIVE.name:paths.PARENT,paths.radial.ARCHIVE.name:model_sha},**{k:src[k] for k in
                ("task","design_sha256","model_sha256","first_trace_sha256","second_trace_sha256","third_trace_sha256","fourth_trace_sha256","prescribed_initial_reset",
                 "limits","kp","kd","control_hz","plant_hz","payload_kg")},fifth_trace_sha256=run["trace_sha256"],handoff=state,
                request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision,source_reference_s=site["source_reference_s"],
                original_authored_time_s=site["authored_time_s"],start_tick=200,deadline_tick=240,deadline_s=7.5,result=result,
                final_waypoint_passed=result["status"]=="passed",successors=[],
                scope="Prescribed rest before leg one; achieved handoff through six legs on a revised clock")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
