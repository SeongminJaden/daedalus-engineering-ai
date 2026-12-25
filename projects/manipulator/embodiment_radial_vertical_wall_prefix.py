"""Replay up to three vertical legs on the 4 mm arm with candidate-derived feedback."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_response as wall
from . import embodiment_radial_vertical_placement_two_second_leg as second

paths=wall.paths
timing=wall.source.timing
PARENT="5ac8dc6de5888ec9090e118ffc14153c291ccba835b6b75389de82219273e7a3"
ARCHIVE=wall.ARCHIVE.with_name("embodiment-radial-vertical-wall-prefix-v1.json")


def path_rows(arm,props,start,end,src):
    path=[dict(index=i,q_rad=((1-i/16)*np.array(start)+i/16*np.array(end)).tolist()) for i in range(17)]
    rows=paths.transfer.settled.prep.task.rest.sections.evaluate(arm,props,path,src)
    return dict(samples=rows,summary=paths.transfer.wall.waypoint.summarize(rows))


def audit():
    pin=paths.radial.previous.pinned
    comparison=pin(wall.ARCHIVE,PARENT)
    src=pin(second.first.ARCHIVE,second.PARENT)
    frozen_sha=paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,frozen_sha)["model"]
    base=paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arm=paths.transfer.wall.section_arm(base,(40,80,4))
    props=paths.transfer.wall.properties(arm)
    if (props!=comparison["candidate"]["properties"] or src["design_sha256"]!=comparison["baseline"]["properties"]["design_sha256"]
            or src["model_sha256"]!=timing.digest(model) or src["model_sha256"]!=comparison["model_sha256"]
            or src["task"]!=comparison["task"] or src["limits"]!=comparison["limits"]
            or (src["control_hz"],src["plant_hz"],src["kp"],src["kd"],src["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Mismatched design, task, controller or policy")
    state=src["prescribed_start"]
    start=state["q_rad"]
    if state["qd_rad_s"]!=[0.]*6 or start!=state["reference_q_rad"] or start!=next(
            s["ik"]["retarget_q_rad"] for s in src["starts"] if s["name"]==src["selected_start"]):
        raise ValueError("Mismatched prescribed start")
    prep=path_rows(arm,props,src["folded_rest_rad"],start,src)
    initial_tcp=forward_kinematics(arm,start).tool_position().tolist()
    initial_error=math.dist(initial_tcp,src["reference_start_m"])
    if initial_tcp!=src["request"]["tool_xyz"]:
        raise ValueError("Wall altered fixed-start FK")
    active=prep["summary"]["sampled_pass"] and initial_error<=.0001
    goals=[src["goal_m"]]+[s["goal_m"] for s in src["successors"]]
    rows=[]
    elapsed=0
    measure=timing.physics.schedule.stock_evaluator(arm)
    for i,ticks in enumerate((40,40,48)):
        goal=goals[i]
        elapsed+=ticks
        row=dict(site=i+1,goal_m=goal,ticks=ticks,deadline_s=elapsed/32,status="blocked",request=None,decision=None,ik=None,path=None,run=None)
        rows.append(row)
        if not active:
            continue
        active=False
        q=state["q_rad"]
        tool=forward_kinematics(arm,q).tool_position().tolist()
        row["request"]=dict(tool_xyz=tool,goal_xyz=goal)
        decision=paths.radial.predict(model,tool,goal)
        row["decision"]=decision
        if decision["command_m"] is None:
            row["status"]="abstained"
            continue
        # All three selected baseline solutions used the carried-state IK seed.
        seeds=[dict(name="carried_q",seed_rad=q,ik=src["starts"][0]["ik"])]
        candidate,=paths.transfer.wall.parent.screen(arm,measure,seeds,dict(xyz_m=[decision["command_m"]]),src["limits"],src["payload_kg"])
        row["ik"]=candidate
        if not candidate["passes"]:
            row["status"]="static_endpoint_failed"
            continue
        end=candidate["ik"]["retarget_q_rad"]
        route=path_rows(arm,props,q,end,src)
        row["path"]=route
        if not route["summary"]["sampled_pass"]:
            row["status"]="static_connection_failed"
            continue
        outcome=timing.replay(arm,state,end,ticks,goal,src["limits"],measure)
        active=outcome["passes"]
        row.update(status="passed" if active else "failed",run=outcome)
        state={k:outcome["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    return dict(schema="daedalus.radial_vertical_wall_prefix.v1",sources={wall.ARCHIVE.name:PARENT,second.first.ARCHIVE.name:second.PARENT,
                paths.radial.ARCHIVE.name:frozen_sha},properties=props,baseline_design_sha256=src["design_sha256"],
                **{k:src[k] for k in ("task","model_sha256","payload_kg","limits","control_hz","plant_hz","kp","kd","folded_rest_rad",
                "prescribed_start","selected_start","achieved_commissioning")},initial_tcp_m=initial_tcp,initial_error_m=initial_error,
                static_preparation=prep,rows=rows,prefix_passed=all(s["status"]=="passed" for s in rows),
                successors=[dict(goal_m=g,status="unassessed_outside_scope" if active else "blocked_by_predecessor") for g in goals[3:]],
                scope="Matched prescribed start, 17 static preparation samples, candidate controller/plant/beam/stock, first three legs only")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
