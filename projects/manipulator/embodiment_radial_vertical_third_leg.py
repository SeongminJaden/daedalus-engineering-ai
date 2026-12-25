"""Continue one 40-tick vertical subgoal from the second achieved handoff."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_second_leg as second

prior=second.prior
paths=prior.baseline.paths
PARENT="21ac66f6fa4a211f8676b2bca194b681e494fddf572928d74041719117dd2963"
ARCHIVE=second.ARCHIVE.with_name("embodiment-radial-vertical-third-leg-v1.json")


def execute(arm,props,state,goal,decision,roster,src):
    result=dict(status="abstained",seeds=[],selected=None,run=None)
    if decision["command_m"] is not None:
        measure=prior.physics.schedule.stock_evaluator(arm)
        seeds=[dict(name="carried_q",seed_rad=state["q_rad"],ik=roster["seed_rows"][0]["ik"]),*roster["seed_rows"]]
        rows=paths.transfer.wall.parent.screen(arm,measure,seeds,dict(xyz_m=[decision["command_m"]]),src["limits"],src["payload_kg"])
        for row in rows:
            row["path"]=None
            ik=row["ik"]
            row["from_start_norm_rad"]=math.dist(state["q_rad"],ik["retarget_q_rad"]) if ik else None
            if row["passes"]:
                end=ik["retarget_q_rad"]
                samples=[dict(index=i,q_rad=((1-i/16)*np.array(state["q_rad"])+(i/16)*np.array(end)).tolist()) for i in range(17)]
                checked=paths.transfer.settled.prep.task.rest.sections.evaluate(arm,props,samples,src)
                row["path"]=dict(summary=paths.transfer.wall.waypoint.summarize(checked),samples=checked)
        chosen=paths.choose(rows,True)
        result.update(status="no_sampled_connection",seeds=rows,selected=chosen)
        if chosen is not None:
            candidate=next(r for r in rows if r["name"]==chosen)
            outcome=prior.replay(arm,state,candidate["ik"]["retarget_q_rad"],40,goal,src["limits"],measure)
            result.update(status="passed" if outcome["passes"] else "failed",run=outcome)
    return result


def audit():
    pin=paths.radial.previous.pinned
    src=pin(second.ARCHIVE,PARENT)
    roster=pin(paths.commission.ARCHIVE,paths.PARENT)
    model_sha=paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    run=src["result"]["run"]
    if (src["result"]["status"]!="passed" or src["deadline_tick"]!=80 or not all(run["checks"].values()) or run["trace_sha256"]!=prior.digest(run["trace"])
            or src["model_sha256"]!=prior.digest(model) or src["task"]!=roster["task"] or src["limits"]!=roster["limits"]
            or src["design_sha256"]!=roster["design_sha256"] or (src["kp"],src["kd"],src["control_hz"],src["plant_hz"],src["payload_kg"])!=(36,12,32,256,.125)):
        raise ValueError("Incompatible frozen first leg or control protocol")
    final=run["trace"][-1]
    state={k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    arm=paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if props["design_sha256"]!=src["design_sha256"] or final["tick"]!=40 or final["time_s"]!=1.25:
        raise ValueError("Changed arm or handoff clock")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    site=roster["subgoals"][2]
    if src["successors"][0]["goal_m"]!=site["goal_m"] or src["successors"][0]["status"]!="unassessed_outside_scope":
        raise ValueError("Third subgoal identity mismatch")
    goal=site["goal_m"]
    decision=paths.radial.predict(model,tool,goal)
    result=execute(arm,props,state,goal,decision,roster,src)
    return dict(schema="daedalus.radial_vertical_third_leg.v1",sources={second.ARCHIVE.name:PARENT,paths.commission.ARCHIVE.name:paths.PARENT,
                paths.radial.ARCHIVE.name:model_sha},task=src["task"],design_sha256=src["design_sha256"],model_sha256=src["model_sha256"],
                first_trace_sha256=src["first_trace_sha256"],second_trace_sha256=run["trace_sha256"],handoff=state,prescribed_initial_reset=src["prescribed_initial_reset"],
                request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision,source_reference_s=site["source_reference_s"],
                original_authored_time_s=site["authored_time_s"],start_tick=80,deadline_tick=120,deadline_s=3.75,
                limits=src["limits"],payload_kg=src["payload_kg"],kp=36,kd=12,control_hz=32,plant_hz=256,result=result,
                successors=[dict(goal_m=s["goal_m"],status="unassessed_outside_scope" if result["status"]=="passed" else "blocked_by_predecessor") for s in roster["subgoals"][3:]],
                scope="First leg began from prescribed synthetic rest; third begins from the second leg’s achieved state")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
