"""One 48-tick challenge for the preferred unexecuted indicator option."""
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap

io,sim = cap.io,cap.sim
ENVELOPE=("embodiment-indicator-operating-envelope-v1.json","d09df8ae4571f760a5a8cda421ceba47cd8486de67f121b3eb633998fd29fdf6")
TICKS=48


def audit():
    decision,mid,prep,donor,model=map(io.pinned,(ENVELOPE,cap.NOMINAL,cap.source.parent.PREP,
                                                 cap.source.NOMINAL,cap.indicator.MODEL))
    study=decision["studies"]["stress_and_fast"]
    option,=[r for r in study["options"] if r["id"] in study["unresolved_preferred_options"]]
    task=mid["task_protocol"]
    state=cap.verify_release(mid)
    key=option["key"]
    ident=task["identity"]
    if (option["ticks"]!=TICKS or option["status"]!="unknown" or key["start"]["identity"]!=ident or
            key["start"]["release_sha256"]!=io.digest(state) or key["rates_hz"]!=[32,256] or
            decision["goal_m"]!=task["goal_m"] or key["payload_kg"]!=task["payload_kg"] or
            key["model_sha256"]!=model["model"]["sha256"] or task["model_sha256"]!=key["model_sha256"]):
        raise ValueError("Different design, commissioning release, task, or policy")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(mid["section_mm"]))
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    old=mid["result"]
    action=cap.indicator.previous.infer(model["model"],old["baseline"],tool,task["goal_m"])
    if (geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or tool!=old["tool_m"] or action!=old["action"]
            or action["command_m"] is None or old["ik"]["position_status"]!="reached" or not old["ik"]["within_joint_limits"]):
        raise ValueError("No matched supported endpoint")
    end=old["ik"]["retarget_q_rad"]
    experiment=dict(sources=dict([ENVELOPE,cap.NOMINAL,cap.source.parent.PREP,cap.source.NOMINAL,cap.indicator.MODEL]),
                    option_id=option["id"],key=key,goal_m=task["goal_m"],caps=task["caps"],limits=task["limits"],
                    ticks=TICKS,action=action,endpoint_q_rad=end,control_ticks=mid["task_ticks"],
                    control_trace_sha256=old["run"]["trace_sha256"])
    seal=io.digest(experiment)
    forecast=cap.timing.forecast(arm,state,end,ident,task["caps"],task["limits"],task["payload_kg"],TICKS)
    run=None
    status="forecast_withheld"
    if forecast["allow"]:
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=cap.loaded.movement(arm,arm,stock,state,end,task["goal_m"],TICKS,ident["inertia_kg_m2"],prep,mass=task["payload_kg"])
        if any(run["trace"][0][k]!=v for k,v in state.items()):
            raise ValueError("Changed achieved release")
        status="issued"
    assessment=cap.parent.replay.guide.mark(task["goal_m"],status,forecast,run,dict(donor,identity=ident,release=state))
    return dict(schema="daedalus.indicator_midwall_fast_trial.v1",protocol=experiment,protocol_sha256=seal,
                forecast=forecast,assessment=assessment,run=run,status=status,control=old["assessment"],
                scope="Prospectively fixed schedule on reused indicator evidence. Forecast margins apply to the reference; "
                      "actual task and beam metrics require a released execution.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
