"""Commission the 4 mm short arm and conditionally execute placement 02 from achieved feedback."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_radial_arch_wall_commissioning as commission
from . import embodiment_radial_vertical_wall_prefix as prefix

paths = prefix.paths
PREP = "4e0c5b1bce417560af670cf8821b36f59424e0f69801d72bfed0e50564f7d387"
PREFIX = "0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a"
HOLD = "26bda5236ef1e6e25a9704b25d48d641d07171ac416ead260ea8bdecdb746f52"
FINAL = "c64bf5b841d760379eaa7b165c14f86fa5810671d7c56ef1a3ec831e0e35f6e7"
PERIODS = ((40,),(40,),(48,),(56,16),(40,),(40,))
STATE = ("q_rad","qd_rad_s","reference_q_rad")


def compact(run):
    return {k:v for k,v in run.items() if k!="trace"} | dict(start=run["trace"][0],terminal=run["trace"][-1])


def execute(arm, measure, props, model, state, goal, periods, starts, src):
    q=state["q_rad"]
    tool=forward_kinematics(arm,q).tool_position().tolist()
    decision=paths.radial.predict(model,tool,goal)
    row=dict(status="abstained",request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision,seeds=[],
             selected=None,movement=None,hold=None,terminal=None)
    if decision["command_m"] is None:
        return row
    seeds=[dict(name="carried_q",seed_rad=q,ik=starts[0]["ik"])]
    if len(periods)==2:
        seeds.extend(starts)
    rows=paths.transfer.wall.parent.screen(arm,measure,seeds,dict(xyz_m=[decision["command_m"]]),src["limits"],src["payload_kg"])
    for r in rows:
        r["path"]=None
        r["from_start_norm_rad"]=math.dist(q,r["ik"]["retarget_q_rad"]) if r["ik"] else None
        if r["passes"]:
            r["path"]=prefix.path_rows(arm,props,q,r["ik"]["retarget_q_rad"],src)
    chosen=paths.choose(rows,True)
    row.update(seeds=rows,selected=chosen,status="no_static_connection")
    if chosen is None:
        return row
    target=next(r["ik"]["retarget_q_rad"] for r in rows if r["name"]==chosen)
    move=prefix.timing.replay(arm,state,target,periods[0],goal,src["limits"],measure)
    row["movement"]=compact(move)
    run=move
    if len(periods)==2 and all(v is True for k,v in move["checks"].items() if k!="tracking"):
        held={k:move["trace"][-1][k] for k in STATE}
        run=prefix.timing.replay(arm,held,target,periods[1],goal,src["limits"],measure)
        row["hold"]=compact(run)
    passed=run["passes"] and (len(periods)==1 or row["hold"] is not None)
    row.update(status="passed" if passed else "failed",terminal={k:run["trace"][-1][k] for k in STATE})
    return row


def audit():
    pin=paths.radial.previous.pinned
    files={prefix.ARCHIVE.name:PREFIX,"embodiment-radial-vertical-placement-two-v1.json":prefix.second.PARENT,
           "embodiment-radial-vertical-wall-fourth-hold-v1.json":HOLD,"embodiment-radial-vertical-wall-after-hold-v1.json":FINAL,
           "embodiment-radial-arch-wall-commissioning-v1.json":PREP,paths.radial.ARCHIVE.name:commission.source.RADIAL_SHA}
    ref,placement,fourth,last,settings,frozen=[pin(prefix.ARCHIVE.with_name(name),sha) for name,sha in files.items()]
    arm=paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,4))
    props=paths.transfer.wall.properties(arm)
    goals=[r["goal_m"] for r in ref["rows"]]+[r["goal_m"] for r in ref["successors"]]
    target=ref["prescribed_start"]["q_rad"]
    start=ref["folded_rest_rad"]
    tcp=forward_kinematics(arm,target).tool_position().tolist()
    if (any(s["properties"]!=props or s["task"]!=placement["task"] for s in (ref,fourth,last))
            or settings["candidate_properties"]!=props or placement["prescribed_start"]!=ref["prescribed_start"]
            or start!=placement["folded_rest_rad"] or tcp!=ref["initial_tcp_m"]
            or goals!=[placement["goal_m"]]+[s["goal_m"] for s in placement["successors"]]
            or fourth["periods_ticks"]!=list(PERIODS[3]) or not fourth["passes"] or not last["final_waypoint_passed"]
            or [r["ticks"] for r in ref["rows"]+last["rows"]]!=[40,40,48,40,40]
            or any(settings[k]!=ref[k] for k in ("payload_kg","kp","kd","limits","control_hz","plant_hz","model_sha256"))
            or prefix.timing.digest(frozen["model"])!=ref["model_sha256"]):
        raise ValueError("Changed placement, model, geometry or schedule")
    path=prefix.path_rows(arm,props,start,target,ref)
    if path!=ref["static_preparation"]:
        raise ValueError("Static preparation differs from pinned path")
    measure=prefix.timing.physics.schedule.stock_evaluator(arm)
    move=hold=state=None
    reason="static_preparation_failed"
    if path["summary"]["sampled_pass"]:
        move=commission.settled.prep.run(arm,measure,start,target,tcp,64,ref["limits"])
        reason="moving_preparation_failed"
        if all(move["checks"][k] is True for k in commission.MOVEMENT_GATES):
            hold=commission.settled.phase(arm,measure,move["terminal"],None,tcp,ref["limits"],64)
            end=hold["terminal"]
            error=max(abs(a-b) for a,b in zip(end["q_rad"],target,strict=True))
            speed=max(map(abs,end["qd_rad_s"]))
            hold.update(terminal_joint_error_rad=error,terminal_speed_rad_s=speed)
            hold["checks"].update(terminal_joint=error<=settings["hold_joint_limit_rad"],
                                  terminal_speed=speed<=settings["hold_speed_limit_rad_s"])
            reason="settled_handoff_failed"
            if all(v is True for v in hold["checks"].values()):
                state={k:end[k] for k in STATE}
                reason=None
    handoff=state
    rows=[]
    elapsed=80
    for i,(goal,periods) in enumerate(zip(goals,PERIODS,strict=True)):
        elapsed+=sum(periods)
        row=dict(site=i+1,goal_m=goal,periods_ticks=periods,scheduled_deadline_s=elapsed/32)
        if state is None:
            row.update(status="blocked",request=None,decision=None,selected=None,movement=None,hold=None,terminal=None)
        else:
            row.update(execute(arm,measure,props,frozen["model"],state,goal,periods,placement["starts"],ref))
        state=row["terminal"] if row["status"]=="passed" else None
        rows.append(row)
    return dict(schema="daedalus.radial_vertical_wall_commissioning.v1",sources=files,task=ref["task"],
                properties=props,model_sha256=ref["model_sha256"],limits=ref["limits"],
                hold_joint_limit_rad=settings["hold_joint_limit_rad"],hold_speed_limit_rad_s=settings["hold_speed_limit_rad_s"],
                initial_rest_rad=start,preparation_target_rad=target,static_path_sha256=prefix.timing.digest(path),
                static_checks=path["summary"],movement=move,hold=hold,commissioning_block_reason=reason,
                achieved_handoff=handoff,original_prescribed_start=ref["prescribed_start"],sites=rows,
                route_pass=all(r["status"]=="passed" for r in rows),
                scope="Arch commissioning clock transferred to a reused vertical placement; feedback from own simulated state")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
