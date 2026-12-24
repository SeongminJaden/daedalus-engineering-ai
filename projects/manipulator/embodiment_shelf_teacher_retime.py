"""One fixed 20-tick first transition for the archived shelf abstention supervisor."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_abstention_supervisor as supervisor

SHA = "235278fbf28bdb64edf59af3160d000be469785dafbdb649bfd5285f9e32b408"
ARCHIVE = supervisor.ARCHIVE.with_name("embodiment-shelf-teacher-retime-v1.json")
TICKS = 20
prior = supervisor.prior
physics = supervisor.settled.physics


def first_leg(arm,measure,state,first,limits):
    knots=[state["reference_q_rad"],first["ik"]["retarget_q_rad"]]
    refs=[dict(time_s=i/32,reference_q_rad=physics.loaded.reference(knots,[TICKS],i)[0].tolist()) for i in range(TICKS+1)]
    sim,beam=physics.loaded.phase(arm,np.array(state["q_rad"]),np.array(state["qd_rad_s"]),knots,[TICKS],
                                  first["goal_m"],refs,limits)
    trace=sim["trace"]
    stock=[measure(row) for row in trace]
    failures=[dict(tick=80+s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    checks=dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==TICKS,
                unclipped=sim["clipped_commands"]==0,stock=not failures and all(len(s["pairs"])==10 for s in stock))
    original=next((r for r in trace if r["tick"]==16),None)
    return dict(start_tick=80,deadline_s=(80+TICKS)/32,start=trace[0],terminal=trace[-1],
                original_deadline_state=original,metrics=physics.parent.metrics(sim,beam),checks=checks,
                min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),failed_pairs=failures,
                trace_sha256=prior.source.bc._digest(trace),stock_sha256=prior.source.bc._digest(stock),
                references_sha256=prior.source.bc._digest(refs))


def audit():
    src=prior.source.pinned(supervisor.ARCHIVE,SHA)
    model=prior.source.pinned(prior.source.ARCHIVE,prior.SHA)["model"]
    wall=supervisor.shelf.transfer.wall
    arm=wall.section_arm(prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02),(40,80,3.5))
    first,old_second=src["sites"]
    if (src["adapted_sha256"]!=prior.source.bc._digest(model) or wall.properties(arm)["design_sha256"]!=src["design_sha256"]
        or src["teacher_content_sha256"]!=prior.source.bc.teacher()["content_sha256"] or src["limits"]!=prior.LIMITS
        or first["status"]!="failed" or old_second["status"]!="blocked" or first["decision"]["command_m"] is not None
        or first["command_source"]!="deterministic_gain_one_teacher" or first["command_m"]!=first["goal_m"]
        or (src["control_hz"],src["plant_hz"],src["kp"],src["kd"],src["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Changed control, command or plant")
    measure=physics.schedule.stock_evaluator(arm)
    run=first_leg(arm,measure,src["initial_state"],first,src["limits"])
    passed=all(v is True for v in run["checks"].values())
    retimed=dict(first,deadline_s=run["deadline_s"],run=run,status="passed" if passed else "failed")
    second=dict(old_second,deadline_s=3.625)
    if passed:
        state=run["terminal"]
        goal=second["goal_m"]
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        decision=prior.dispatch("adapted",model,tool,goal)
        source,cmd=supervisor.choose(decision,goal)
        ik=prior.source.bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
        second.update(request=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=src["adapted_sha256"]),
                      decision=decision,command_source=source,command_m=cmd,ik=ik,status="ik_failed")
        if ik["position_status"]=="reached" and ik["within_joint_limits"]:
            next_run=supervisor.settled.phase(arm,measure,state,ik["retarget_q_rad"],goal,src["limits"],100)
            second.update(run=next_run,status="passed" if all(v is True for v in next_run["checks"].values()) else "failed")
    return dict(schema="daedalus.shelf_teacher_retime.v1",sources={supervisor.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA},
                baseline_statuses=[s["status"] for s in src["sites"]],baseline_metrics=first["run"]["metrics"],
                baseline_deadlines_s=[s["deadline_s"] for s in src["sites"]],sites=[retimed,second],
                sequence_pass=passed and second["status"]=="passed",**{k:src[k] for k in (
                "task","adapted_sha256","teacher_content_sha256","design_sha256","payload_kg","limits","control_hz","plant_hz","kp","kd")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
