"""Single four-tick hold following the previously failed 20-tick teacher shelf movement."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_teacher_retime as retime

SHA = "450c88cbac98e319959e138231c303d9c6f9301de45aad03fe84aa64f879cdda"
ARCHIVE = retime.ARCHIVE.with_name("embodiment-shelf-teacher-hold-v1.json")
TICKS = 4


def audit():
    prior = retime.prior
    src = prior.source.pinned(retime.ARCHIVE,SHA)
    model = prior.source.pinned(prior.source.ARCHIVE,prior.SHA)["model"]
    first,blocked = src["sites"]
    previous = first["run"]
    limits = src["limits"]
    wall = retime.supervisor.shelf.transfer.wall
    arm = wall.section_arm(prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02),(40,80,3.5))
    if (previous["deadline_s"]!=3.125 or first["status"]!="failed" or blocked["status"]!="blocked"
        or {k for k,v in previous["checks"].items() if v is not True}!={"tracking"}
        or src["adapted_sha256"]!=prior.source.bc._digest(model) or limits!=prior.LIMITS
        or src["teacher_content_sha256"]!=prior.source.bc.teacher()["content_sha256"]
        or wall.properties(arm)["design_sha256"]!=src["design_sha256"]
        or (src["control_hz"],src["plant_hz"],src["kp"],src["kd"],src["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Incompatible failed control or simulation protocol")
    last = previous["terminal"]
    ref = last["reference_q_rad"]
    refs = [dict(time_s=i/32,reference_q_rad=ref) for i in range(TICKS+1)]
    sim,beam = retime.physics.loaded.phase(arm,np.array(last["q_rad"]),np.array(last["qd_rad_s"]),
                                         [ref],[TICKS],first["goal_m"],refs,limits)
    measure = retime.physics.schedule.stock_evaluator(arm)
    trace = sim["trace"]
    stock = [measure(r) for r in trace]
    failures = [dict(tick=100+s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    checks = dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==TICKS,
                  unclipped=sim["clipped_commands"]==0,stock=not failures and all(len(s["pairs"])==10 for s in stock))
    release = all(v is True for v in checks.values())
    state = trace[-1]
    second = dict(blocked,deadline_s=3.75)
    if release:
        goal=second["goal_m"]
        tcp=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        d=prior.dispatch("adapted",model,tcp,goal)
        source,cmd=retime.supervisor.choose(d,goal)
        ik=prior.source.bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        second.update(request=dict(tool_xyz=tcp,goal_xyz=goal,model_sha256=src["adapted_sha256"]),decision=d,
                      command_source=source,command_m=cmd,ik=ik,status="ik_failed")
        if ik["position_status"]=="reached" and ik["within_joint_limits"]:
            run=retime.supervisor.settled.phase(arm,measure,state,ik["retarget_q_rad"],goal,limits,104)
            second.update(run=run,status="passed" if all(v is True for v in run["checks"].values()) else "failed")
    return dict(schema="daedalus.shelf_teacher_hold.v1",sources={retime.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA},
                first_command_source=first["command_source"],first_policy_decision=first["decision"],
                baseline_16_tick_metrics=src["baseline_metrics"],baseline_20_tick_metrics=previous["metrics"],
                baseline_20_tick_trace_sha256=previous["trace_sha256"],baseline_statuses=src["baseline_statuses"],
                hold=dict(start_tick=100,deadline_s=3.25,trace=trace,metrics=retime.physics.parent.metrics(sim,beam),
                          checks=checks,failed_pairs=failures,min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),
                          stock_sha256=prior.source.bc._digest(stock)),released=release,second=second,
                sequence_pass=release and second["status"]=="passed",
                **{k:src[k] for k in ("task","adapted_sha256","teacher_content_sha256","design_sha256","payload_kg","limits","control_hz","plant_hz","kp","kd")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
