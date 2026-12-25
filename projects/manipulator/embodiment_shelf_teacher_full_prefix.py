"""Fixed 4 mm shelf route from the configured rest; all handoffs use achieved states."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_teacher_section_replay as matched

SHA = "265fd90133e7a9e9f8a486300b755691f0a948c0a3c9c7eb39f19cc33e4d6951"
ARCHIVE = matched.ARCHIVE.with_name("embodiment-shelf-teacher-full-prefix-v1.json")
hold = matched.screen.source
retime = hold.retime
supervisor = retime.supervisor
shelf = supervisor.shelf
prior = shelf.prior


def fixed_hold(arm, measure, state, goal, limits):
    ref=state["reference_q_rad"]
    refs=[dict(time_s=i/32,reference_q_rad=ref) for i in range(5)]
    sim,beam=retime.physics.loaded.phase(arm,np.array(state["q_rad"]),np.array(state["qd_rad_s"]),
                                         [ref],[4],goal,refs,limits)
    trace=sim["trace"]
    stock=[measure(r) for r in trace]
    failed=[dict(tick=100+s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    return dict(start_tick=100,deadline_s=3.25,trace=trace,metrics=retime.physics.parent.metrics(sim,beam),
                checks=dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==4,
                            unclipped=sim["clipped_commands"]==0,stock=not failed and all(len(s["pairs"])==10 for s in stock)),
                failed_pairs=failed,min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),
                stock_sha256=prior.source.bc._digest(stock),trace_sha256=prior.source.bc._digest(trace))


def sites(arm,model,goals,preparation,limits):
    measure=retime.physics.schedule.stock_evaluator(arm)
    active=preparation["released"]
    state=preparation["hold"]["terminal"] if active else None
    rows=[]
    for i,goal in enumerate(goals):
        row=dict(site=i+1,goal_m=goal,deadline_s=(3.25,3.75)[i],status="blocked",request=None,decision=None,
                 command_source=None,command_m=None,ik=None,run=None,hold=None)
        rows.append(row)
        if not active:
            continue
        active=False
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        d=prior.dispatch("adapted",model,tool,goal)
        source,cmd=supervisor.choose(d,goal)
        ik=prior.source.bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        row.update(request=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=prior.source.bc._digest(model)),
                   decision=d,command_source=source,command_m=cmd,ik=ik,status="ik_failed")
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        if i==0:
            run=retime.first_leg(arm,measure,state,row,limits)
            row.update(run=run,status="movement_failed")
            if not all(v is True for k,v in run["checks"].items() if k!="tracking"):
                continue
            h=fixed_hold(arm,measure,run["terminal"],goal,limits)
            row["hold"]=h
            active=all(v is True for v in h["checks"].values())
            state=h["trace"][-1]
        else:
            run=supervisor.settled.phase(arm,measure,state,ik["retarget_q_rad"],goal,limits,104)
            row["run"]=run
            active=all(v is True for v in run["checks"].values())
        row["status"]="passed" if active else "failed"
    return rows


def audit():
    pin=prior.source.pinned
    paired=pin(matched.ARCHIVE,SHA)
    control=pin(hold.ARCHIVE,matched.screen.SHA)
    origin=pin(shelf.ARCHIVE,supervisor.SHA)
    model=pin(prior.source.ARCHIVE,prior.SHA)["model"]
    wall=shelf.transfer.wall
    arm=wall.section_arm(prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02),(40,80,4))
    if (paired["cases"]["3.5"]["run"]!=control["second"]["run"] or control["task"]!=origin["task"]
        or paired["cases"]["4.0"]["properties"]!=wall.properties(arm)
        or prior.source.bc._digest(model)!=control["adapted_sha256"] or origin["limits"]!=prior.LIMITS
        or control["teacher_content_sha256"]!=prior.source.bc.teacher()["content_sha256"]
        or (origin["kp"],origin["kd"],origin["payload_kg"],origin["control_hz"],origin["plant_hz"])!=(36,12,.125,32,256)):
        raise ValueError("Mismatched design, control or protocol")
    # The preparation primitive treats the first point as its destination, then
    # queries any remaining sites. Supply the destination alone to stop at release.
    prefix=shelf.transfer.evaluate(arm,dict(xyz_m=origin["task"]["xyz_m"][:1]),origin["result"]["starts"],
                                   origin["folded_start_rad"],model,origin)
    if prefix.pop("sites"):
        raise ValueError("Unexpected task request during preparation")
    del prefix["sequence_pass"]
    rows=sites(arm,model,origin["task"]["xyz_m"][1:],prefix,origin["limits"])
    return dict(schema="daedalus.shelf_teacher_full_prefix.v1",sources={matched.ARCHIVE.name:SHA,hold.ARCHIVE.name:matched.screen.SHA,
                shelf.ARCHIVE.name:supervisor.SHA,prior.source.ARCHIVE.name:prior.SHA},preparation=prefix,sites=rows,
                sequence_pass=all(r["status"]=="passed" for r in rows),folded_start_rad=origin["folded_start_rad"],
                control_second=control["second"]["run"],matched_start_second=paired["cases"]["4.0"]["run"],
                teacher_content_sha256=control["teacher_content_sha256"],**{k:origin[k] for k in ("task","adapted_sha256","payload_kg",
                "limits","kp","kd","control_hz","plant_hz","joint_endpoint_limit_rad","terminal_speed_limit_rad_s")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
