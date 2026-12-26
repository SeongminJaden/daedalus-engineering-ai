"""Predeclared 32/48/64-tick screen on the lighter arm's achieved 150 g release."""
from core.assembly import forward_kinematics
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_load_retiming as timing

io,sim,parent,source=timing.io,timing.sim,timing.parent,timing.source
COMPARATOR=("embodiment-indicator-loaded-comparator-v1.json","3cda8ac013308ff5e7729f9a1a64ea908dbd67953ee25e11bc618ac180961cf5")


def audit():
    comparator,donor,prep,model=map(io.pinned,(COMPARATOR,source.NOMINAL,source.parent.PREP,timing.choice.indicator.MODEL))
    task=comparator["task_protocol"]
    old=comparator["result"]
    hold=comparator["phases"]["hold"]
    if (not hold["released"] or hold["failures"] or io.digest(hold["run"]["trace"])!=hold["run"]["trace_sha256"]
            or not comparator["phases"]["movement"]["released"] or old["status"]!="forecast_withheld"
            or old["run"] is not None or task["payload_kg"]!=.150 or task["limits"]!=prep["limits"]):
        raise ValueError("Invalid commissioning or prior task control")
    state={k:hold["run"]["trace"][-1][k] for k in source.base.STATE}
    identity=task["identity"]
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(comparator["section_mm"]))
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    if (state!=comparator["release"] or io.digest(state)!=old["release_sha256"] or tool!=old["tool_m"] or
            geo.properties(arm)["design_sha256"]!=identity["arm_sha256"] or identity!=donor["identity"]
            or task["model_sha256"]!=model["model"]["sha256"]):
        raise ValueError("Different achieved state, design or policy")
    action=timing.choice.indicator.previous.infer(model["model"],old["baseline"],tool,task["goal_m"])
    if action!=old["action"] or action["command_m"] is None or old["ik"]["position_status"]!="reached" or not old["ik"]["within_joint_limits"]:
        raise ValueError("Changed task command or unavailable IK")
    end=old["ik"]["retarget_q_rad"]
    roster=[]
    for ticks in timing.TICKS:
        forecast=timing.forecast(arm,state,end,identity,task["caps"],task["limits"],task["payload_kg"],ticks)
        if ticks==48 and forecast!=old["forecast"]:
            raise ValueError("48-tick forecast parity failed")
        roster.append(dict(ticks=ticks,seconds=ticks/32,forecast=forecast))
    chosen=timing.shortest(roster)
    receipt=dict(sources=dict([COMPARATOR,source.NOMINAL,source.parent.PREP,timing.choice.indicator.MODEL]),roster=roster,
                 selected_ticks=chosen,release_sha256=io.digest(state),identity=identity,action=action,ik=old["ik"],task=task,
                 rule="First forecast-eligible schedule in 32,48,64; at most one replay",rates_hz=[32,256])
    seal=io.digest(receipt)
    run=assessment=None
    if chosen is not None:
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=loaded.movement(arm,arm,stock,state,end,task["goal_m"],chosen,identity["inertia_kg_m2"],prep,mass=task["payload_kg"])
        assessment=parent.replay.guide.mark(task["goal_m"],"issued",roster[timing.TICKS.index(chosen)]["forecast"],run,
                                           dict(donor,release=state))
    return dict(schema="daedalus.indicator_light_retiming.v1",receipt=receipt,receipt_sha256=seal,run=run,assessment=assessment,
                heavier_selected_control=comparator["control_assessment"],scope="Retrospective schedule intervention on the "
                "lighter comparator's independently commissioned 150 g release. Original design selection is unchanged; "
                "unexecuted schedules have no physical outcomes.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
