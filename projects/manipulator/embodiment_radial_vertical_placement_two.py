"""Transfer the frozen first-leg schedule to vertical_approach-02 with gated initialization."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_sixth_leg as sixth

third=sixth.third
paths=third.paths
commission=paths.commission
PARENT="db3abad3530f0696cae8fa65474f854b66068058363ff90de8206aa6f0a217ad"
ARCHIVE=sixth.ARCHIVE.with_name("embodiment-radial-vertical-placement-two-v1.json")


def audit():
    pin=paths.radial.previous.pinned
    first=pin(sixth.ARCHIVE,PARENT)
    source=pin(commission.ARCHIVE,paths.PARENT)
    composed=pin(commission.composition.ARCHIVE,commission.PARENT)
    pre=commission.composition.preflight
    model_sha=pre.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    name="vertical_approach-02"
    doc=pin(pre.tasks.MANIFEST.with_name(name+".json"),pre.FILES[name])
    route,=[r for r in composed["rows"] if r["task"]["demo_id"]==name]
    base=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(base,(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if (props["design_sha256"]!=first["design_sha256"] or first["design_sha256"]!=source["design_sha256"]
            or composed["design_sha256"]!=first["design_sha256"] or composed["model_sha256"]!=first["model_sha256"]
            or first["model_sha256"]!=third.prior.digest(model) or not first["final_waypoint_passed"]
            or first["limits"]!=source["limits"] or (first["kp"],first["kd"],first["control_hz"],first["plant_hz"],first["payload_kg"])!=(36,12,32,256,.125)
            or route["task"]["content_sha256"]!=doc["content_sha256"] or doc["split"]!="held_out"
            or route["task"]["lineage"]!=first["task"]["lineage"] or route["task"]["demo_id"]==first["task"]["demo_id"]
            or route["segments"][0]["start"]!=doc["samples"][0]):
        raise ValueError("Task, design, fit or transferred protocol mismatch")
    measure=third.prior.physics.schedule.stock_evaluator(arm)
    starts=paths.transfer.wall.parent.screen(arm,measure,source["seed_rows"],dict(xyz_m=[s["xyz"] for s in doc["samples"]]),first["limits"],first["payload_kg"])
    selected=paths.transfer.wall.parent.seq.roster.seeds.select(starts)
    folded=source["folded_rest_rad"]
    sub=route["segments"][0]["steps"][0]
    goal=sub["request"]["goal_xyz"]
    prep=state=request=decision=None
    result=dict(status="blocked_no_start",seeds=[],selected=None,run=None)
    if selected is not None:
        chosen=next(s for s in starts if s["name"]==selected)
        end=chosen["ik"]["retarget_q_rad"]
        grid=[dict(index=i,q_rad=((1-i/16)*np.array(folded)+(i/16)*np.array(end)).tolist()) for i in range(17)]
        rows=paths.transfer.settled.prep.task.rest.sections.evaluate(arm,props,grid,first)
        if rows[-1]["load"]!=chosen["static"] or rows[-1]["stock_sha256"]!=third.prior.digest(chosen["stock"]):
            raise ValueError("Preparation endpoint mismatch")
        prep=dict(samples=rows,summary=paths.transfer.wall.waypoint.summarize(rows))
        result["status"]="blocked_static_preparation"
        if prep["summary"]["sampled_pass"]:
            state=dict(q_rad=end,qd_rad_s=[0.]*6,reference_q_rad=end)
            tool=forward_kinematics(arm,end).tool_position().tolist()
            request=dict(tool_xyz=tool,goal_xyz=goal)
            decision=paths.radial.predict(model,tool,goal)
            result=third.execute(arm,props,state,goal,decision,dict(seed_rows=starts),first)
    return dict(schema="daedalus.radial_vertical_placement_two.v1",sources={sixth.ARCHIVE.name:PARENT,
                commission.ARCHIVE.name:paths.PARENT,commission.composition.ARCHIVE.name:commission.PARENT,
                paths.radial.ARCHIVE.name:model_sha,name+".json":pre.FILES[name]},task=route["task"],
                reference_start_m=doc["samples"][0]["xyz"],goal_m=goal,source_reference_s=sub["reference_time_s"],
                **{k:first[k] for k in ("design_sha256","model_sha256","limits","payload_kg","kp","kd","control_hz","plant_hz")},
                duration_ticks=40,deadline_s=1.25,starts=starts,selected_start=selected,preparation=prep,
                folded_rest_rad=folded,prescribed_start=state,achieved_commissioning=None,
                request=request,decision=decision,result=result,
                successors=[dict(goal_m=s["request"]["goal_xyz"],status="unassessed_outside_scope" if result["status"]=="passed"
                                 else "blocked_by_predecessor") for s in [v for seg in route["segments"] for v in seg["steps"]][1:]],
                scope="Second placement of the same translated template; conditional first leg only")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
