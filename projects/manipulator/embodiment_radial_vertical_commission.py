"""Commissioning preflight and a fixed integer-tick schedule for one registered vertical placement."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_subgoals as composition

radial = composition.radial
transfer = composition.preflight.selection.transfer
PARENT = "3cc03615e171ff142468eee1c6579d4e03cb5fdbca3a86f624aeb185178895a7"
ARCHIVE = composition.ARCHIVE.with_name("embodiment-radial-vertical-commission-v1.json")


def audit():
    pin=radial.previous.pinned
    parent=pin(composition.ARCHIVE,PARENT)
    wall=transfer.wall
    rest=transfer.settled.prep.task.rest
    prior=pin(wall.parent.ARCHIVE,wall.straight.SHA)
    commission=pin(rest.ARCHIVE,transfer.settled.prep.task.SHA)
    frozen=pin(radial.ARCHIVE,composition.preflight.selection.first.RADIAL_SHA)
    doc_id="vertical_approach-01"
    doc=pin(composition.preflight.tasks.MANIFEST.with_name(doc_id+".json"),composition.preflight.FILES[doc_id])
    route,=[r for r in parent["rows"] if r["task"]["demo_id"]==doc_id]
    base=radial.bc._changed_forearm_length(radial.bc.build_arm(),-.02)
    arm=wall.section_arm(base,(40,80,3.5))
    props=wall.properties(arm)
    if (parent["design_sha256"]!=props["design_sha256"] or parent["model_sha256"]!=radial.bc._digest(frozen["model"])
            or doc["content_sha256"]!=route["task"]["content_sha256"] or doc["split"]!="held_out"
            or "static_evaluation" not in doc["permitted_use"] or "kinematic_rollout" not in doc["permitted_use"]
            or any(s["partition_count"]!=3 for s in route["segments"])):
        raise ValueError("Incompatible design, task, model or schedule")
    task=dict(xyz_m=[r["xyz"] for r in doc["samples"]])
    seeds=prior["cases"]["short"]["starts"]
    protocol=dict(limits=prior["limits"],payload_kg=prior["payload_kg"])
    measure=transfer.settled.physics.schedule.stock_evaluator(arm)
    starts=wall.parent.screen(arm,measure,seeds,task,protocol["limits"],protocol["payload_kg"])
    selected=wall.parent.seq.roster.seeds.select(starts)
    entry=commission["cases"]["short"]
    if entry["selected"]!="40x80x3.5/folded" or entry["design_sha256"]["40x80x3.5"]!=props["design_sha256"]:
        raise ValueError("Invalid folded rest")
    folded=entry["options"][entry["selected"]]["start_rad"]
    preparation=None
    q=None
    reason="no_qualifying_start"
    if selected is not None:
        chosen=next(r for r in starts if r["name"]==selected)
        target=chosen["ik"]["retarget_q_rad"]
        path=[dict(index=i,q_rad=((1-i/16)*np.array(folded)+i/16*np.array(target)).tolist()) for i in range(17)]
        checks=rest.sections.evaluate(arm,props,path,protocol)
        if checks[-1]["load"]!=chosen["static"] or checks[-1]["stock_sha256"]!=radial.bc._digest(chosen["stock"]):
            raise ValueError("Start and path endpoint mismatch")
        preparation=dict(samples=checks,summary=wall.waypoint.summarize(checks))
        reason="static_preparation_failed"
        if preparation["summary"]["sampled_pass"]:
            q=target
            reason=None
    rows=[]
    for segment in route["segments"]:
        for sub in segment["steps"]:
            tick=8*(len(rows)+1)
            goal=sub["request"]["goal_xyz"]
            row=dict(goal_m=goal,source_reference_s=sub["reference_time_s"],authored_tick=tick,authored_time_s=tick/32,
                     status="blocked",reason=reason,request=None,decision=None,ik=None,endpoint=None)
            rows.append(row)
            if q is None:
                continue
            tool=forward_kinematics(arm,q).tool_position().tolist()
            decision=radial.predict(frozen["model"],tool,goal)
            row.update(request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision)
            if decision["command_m"] is None:
                row.update(status="abstained",reason="outside_support")
            else:
                ik=radial.bc.solve_position(arm,decision["command_m"],q,.0001,[4.]*6,70,2700.)
                row["ik"]=ik
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    solved=ik["retarget_q_rad"]
                    endpoint,=rest.sections.evaluate(arm,props,[dict(index=tick,q_rad=solved)],protocol)
                    row["endpoint"]=endpoint
                    error=math.dist(forward_kinematics(arm,solved).tool_position(),goal)
                    row["rigid_goal_error_m"]=error
                    if all(endpoint["checks"].values()) and error<=protocol["limits"]["goal_limit_m"]:
                        row["status"]="passed_static_endpoint"
                        q=solved
                        continue
                    row.update(status="failed",reason="static_endpoint_rejected")
                else:
                    row.update(status="failed",reason="ik_failed")
            reason=row["reason"]
            q=None
    return dict(schema="daedalus.radial_vertical_commission.v1",sources={composition.ARCHIVE.name:PARENT,
                radial.ARCHIVE.name:composition.preflight.selection.first.RADIAL_SHA,wall.parent.ARCHIVE.name:wall.straight.SHA,
                rest.ARCHIVE.name:transfer.settled.prep.task.SHA,doc_id+".json":composition.preflight.FILES[doc_id]},
                task=route["task"],model_sha256=parent["model_sha256"],design_sha256=props["design_sha256"],
                limits=protocol["limits"],payload_kg=protocol["payload_kg"],folded_rest_rad=folded,seed_rows=starts,
                selected=selected,preparation=preparation,control_hz=32,ticks_per_subgoal=8,
                clock_origin="task start after hypothetical commissioning",subgoals=rows,
                dynamic_handoff=None,dynamic_tracking=None,scope="Static commissioning and IK endpoints only")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
