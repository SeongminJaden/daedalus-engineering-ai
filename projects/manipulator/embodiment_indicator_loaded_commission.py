"""150 g commissioning followed by a direct conditional 48-tick indicator request."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission as commissioning
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_load_retiming as timing

io,parent,source,sim=timing.io,timing.parent,timing.source,timing.sim
indicator=timing.choice.indicator
CONTROL=("embodiment-indicator-load-retiming-v1.json","b4a6c9acc6dd7069124a96bafbbea24728c53ff895206e9428f3168a48d8aacc")


def attempt(arm,stock,state,receipt,prep,donor):
    if state is None:
        return dict(status="blocked_commissioning",assessment=None,run=None)
    gate=parent.gate
    station=indicator.station
    refs=(indicator.MODEL,indicator.previous.EVALUATION,station.SEQUENCE,station.lessons.prior.parent.aspect.PRIOR,
          station.lessons.EVALUATION,station.lessons.prior.EXCLUDED,gate.DRAWER,gate.prior.CABLE,source.base.ADAPTER,
          parent.replay.guide.dev.replay.ADAPTER,station.LESSONS,station.lessons.prior.parent.CALIBRATION)
    artifact,old,seq,clip,bore,excluded,drawer,cable,axial,diag,rotated,cal=map(io.pinned,refs)
    fixture=io.pinned(timing.choice.CONTROL)["protocol"]
    hist=indicator.previous.history(seq,donor,clip,bore,excluded,drawer,cable)
    if io.digest(hist)!=old["protocol"]["history_sha256"] or artifact["model"]["sha256"]!=receipt["model_sha256"]:
        raise ValueError("Changed registered inputs")
    hist=gate.prior.rack.ferrule.append_history(hist,[dict(goal_m=r["goal_m"],tool_m=b["leg"]["tool_m"])
                for b in old["results"] for r in old["protocol"]["roster"]])
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    docs={k:io.pinned((k,v)) for k,v in face["sources"].items()}
    train=(trained["train_rows"]+axial["model"]["body"]["synthetic_equivalents"]+diag["model"]["body"]["added"]
           +cable["training_rows"]+cal["training"]+clip["training"]+rotated["training"]+artifact["training"])
    if io.digest(hist)!=fixture["history_sha256"] or io.digest(train)!=fixture["training_sha256"]:
        raise ValueError("Changed historical task or lesson bank")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal=receipt["goal_m"]
    gap=min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in train)
    eligible=(goal==fixture["goal_m"] and gap>=.004 and gate.prior.rack.separation([goal],hist,train)[0]["eligible"])
    try:
        sim.axis.edge.reject_overlap(goal,tool,hist)
    except ValueError:
        eligible=False
    status="excluded"
    base=action=ik=forecast=run=None
    ident=receipt["identity"]
    if eligible:
        base=station.lessons.prior.parent.query(docs,trained,axial["model"],diag["model"],cable["model"],tool,goal)
        action=indicator.previous.infer(artifact["model"],base,tool,goal)
        status=action["status"]
        if action["command_m"] is not None:
            ik=sim.source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                end=ik["retarget_q_rad"]
                forecast=timing.forecast(arm,state,end,ident,receipt["caps"],receipt["limits"],receipt["payload_kg"],48)
                if forecast["allow"]:
                    run=loaded.movement(arm,arm,stock,state,end,goal,48,ident["inertia_kg_m2"],prep,mass=receipt["payload_kg"])
                else:
                    status="forecast_withheld"
            else:
                status="ik_failed"
    assessment=parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
    return dict(status=status,release_sha256=io.digest(state),tool_m=tool,gap_m=gap,baseline=base,action=action,
                ik=ik,forecast=forecast,assessment=assessment,run=run)


def audit():
    old,commission,prep,donor=map(io.pinned,(CONTROL,indicator.station.sequence.RELEASE,source.parent.PREP,source.NOMINAL))
    receipt=old["receipt"]
    if (io.digest(receipt)!=old["receipt_sha256"] or receipt["selected_ticks"]!=48 or receipt["payload_kg"]!=.150
            or commissioning.payload.MASS!=receipt["payload_kg"] or prep["limits"]!=receipt["limits"]
            or receipt["identity"]!=commission["identity"] or receipt["rates_hz"]!=[32,256]
            or old["assessment"]["passed"] is not True):
        raise ValueError("Different frozen choice, task or 150 g load model")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(receipt["section_mm"]))
    case=prep["cases"]["short"]
    if (geo.properties(arm)["design_sha256"]!=receipt["identity"]["arm_sha256"]
            or forward_kinematics(arm,case["target_q_rad"]).tool_position().tolist()!=case["target_tcp_m"]):
        raise ValueError("Changed arm geometry or reference target")
    state={k:commission["phases"]["movement"]["trace"][0][k] for k in source.base.STATE}
    if state["q_rad"]!=case["start_q_rad"] or state["qd_rad_s"]!=[0.]*6 or state["reference_q_rad"]!=state["q_rad"]:
        raise ValueError("Changed folded start")
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    ident=receipt["identity"]
    phases={}
    for name,ticks in (("movement",64),("hold",16)):
        phases[name]=None
        if state is None:
            continue
        phase=commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,ident["inertia_kg_m2"],prep)
        if any(phase["trace"][0][k]!=v for k,v in state.items()):
            raise ValueError("Broken commissioning continuity")
        if phase["checks"]["completed"] and phase["source_reference_sha256"]!=commission["phases"][name]["source_reference_sha256"]:
            raise ValueError("Changed commissioning clock or reference")
        checks=source.parent.commissioning.MOTION_GATES
        if name=="hold":
            checks=(*checks,"terminal_joint","terminal_speed","tracking")
        state=source.parent.phase_handoff(phase,checks,receipt["caps"],ident["mass_kg"])
        failures=[k for k in checks if phase["checks"].get(k) is not True]
        for k,v in (("requested_torque_nm",phase["peak_requested_nm"]),("stress_pa",phase["stress_pa"]),("mass_kg",ident["mass_kg"])):
            if v>receipt["caps"][k]:
                failures.append(k)
        phases[name]=dict(run=phase,failures=failures,released=state is not None)
    return dict(schema="daedalus.indicator_loaded_commission.v1",sources=dict([CONTROL,indicator.station.sequence.RELEASE,
                source.parent.PREP,source.NOMINAL,timing.choice.CONTROL,indicator.MODEL]),identity=ident,target_m=receipt["goal_m"],
                payload_kg=receipt["payload_kg"],rates_hz=receipt["rates_hz"],caps=receipt["caps"],limits=receipt["limits"],phases=phases,
                release=state,task=attempt(arm,stock,state,receipt,prep,donor),load_step_control=old["assessment"],
                scope="Independent synthetic commissioning at 150 g. Direct task request only after qualifying hold. "
                      "The 150 g load-step control started after the two 125 g guide-rail marks; the approach postures differ.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
