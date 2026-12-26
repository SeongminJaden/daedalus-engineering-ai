"""Predeclared intermediate gauge under 150 g; independent commissioning and one 64-tick indicator request."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission as commissioning
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_loaded_commission as selected

indicator,timing,parent=selected.indicator,selected.timing,selected.parent

io,source,sim=selected.io,selected.source,selected.sim
CONTROL=("embodiment-indicator-loaded-commission-v1.json","06a1ab61c01d7299edb012d60b50efa7db112a6ec959b228443f13290f2fcaa6")
TRIAL=("embodiment-indicator-light-retiming-v1.json","41ec58bbf4cdb0edffe5225d32bf62570088b95cfcb4ead88a56986237a6b3e8")
SECTION=(40,80,3.60)
TASK_TICKS=64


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
                forecast=timing.forecast(arm,state,end,ident,receipt["caps"],receipt["limits"],receipt["payload_kg"],TASK_TICKS)
                if forecast["allow"]:
                    run=loaded.movement(arm,arm,stock,state,end,goal,TASK_TICKS,ident["inertia_kg_m2"],prep,mass=receipt["payload_kg"])
                else:
                    status="forecast_withheld"
            else:
                status="ik_failed"
    assessment=parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
    return dict(status=status,release_sha256=io.digest(state),tool_m=tool,gap_m=gap,baseline=base,action=action,
                ik=ik,forecast=forecast,assessment=assessment,run=run)


def audit():
    previous=io.pinned(TRIAL)
    if previous["receipt"]["selected_ticks"] is not None or previous["receipt_sha256"]!=io.digest(previous["receipt"]):
        raise ValueError("Different timing control")
    control,old,donor,prep=map(io.pinned,(CONTROL,selected.CONTROL,source.NOMINAL,source.parent.PREP))
    registration=old["receipt"]
    if (previous["receipt"]["identity"]!=donor["identity"] or old["receipt_sha256"]!=io.digest(registration) or control["payload_kg"]!=commissioning.payload.MASS
            or registration["payload_kg"]!=control["payload_kg"] or control["payload_kg"]!=.150 or
            registration["selected_ticks"]!=48 or tuple(donor["section_mm"])!=(40,80,3.56) or control["target_m"]!=registration["goal_m"]
            or control["identity"]!=registration["identity"] or control["rates_hz"]!=[32,256]
            or donor["caps"]!=control["caps"] or donor["limits"]!=control["limits"] or prep["limits"]!=control["limits"]
            or donor["identity"]["inertia_kg_m2"]!=control["identity"]["inertia_kg_m2"]):
        raise ValueError("Different design pair or task")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),SECTION)
    case=prep["cases"]["short"]
    props=geo.properties(arm)
    if forward_kinematics(arm,case["target_q_rad"]).tool_position().tolist()!=case["target_tcp_m"]:
        raise ValueError("Wrong comparison plant or commissioning target")
    mass=donor["identity"]["mass_kg"]+(props["beam"]["mass_kg"]-donor["properties"]["beam"]["mass_kg"])
    ident=dict(donor["identity"],arm_sha256=props["design_sha256"],mass_kg=mass)
    task=dict(goal_m=registration["goal_m"],model_sha256=registration["model_sha256"],limits=control["limits"],
              identity=ident,payload_kg=control["payload_kg"],caps=control["caps"])
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    state={k:control["phases"]["movement"]["run"]["trace"][0][k] for k in source.base.STATE}
    if state["q_rad"]!=case["start_q_rad"] or state["qd_rad_s"]!=[0.]*6 or state["reference_q_rad"]!=case["start_q_rad"]:
        raise ValueError("Invalid paired folded reset")
    phases={}
    for name,ticks in (("movement",64),("hold",16)):
        phases[name]=None
        if state is None:
            continue
        phase=commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,ident["inertia_kg_m2"],prep)
        if any(phase["trace"][0][k]!=v for k,v in state.items()):
            raise ValueError("Changed achieved start")
        if phase["checks"]["completed"] and phase["source_reference_sha256"]!=control["phases"][name]["run"]["source_reference_sha256"]:
            raise ValueError("Changed reference")
        gates=source.parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        failures=[k for k in gates if phase["checks"].get(k) is not True]
        for k,v in (("requested_torque_nm",phase["peak_requested_nm"]),("stress_pa",phase["stress_pa"]),("mass_kg",ident["mass_kg"])):
            if v>control["caps"][k]:
                failures.append(k)
        state=source.parent.phase_handoff(phase,gates,control["caps"],ident["mass_kg"])
        phases[name]=dict(run=phase,failures=failures,released=state is not None)
    result=attempt(arm,stock,state,task,prep,donor)
    return dict(schema="daedalus.indicator_intermediate_wall.v1",sources=dict([TRIAL,CONTROL,selected.CONTROL,source.NOMINAL,source.parent.PREP]),
                retained_choice=control["identity"],control_assessment=control["task"]["assessment"],control_release_sha256=io.digest(control["release"]),
                properties=props,identity=ident,section_mm=SECTION,task_ticks=TASK_TICKS,task_protocol=task,phases=phases,release=state,result=result,
                scope="Paired 150 g commissioning from the same folded rest. Fixed 64/16 commissioning and a single 64-tick task; heavier control used 48 ticks. "
                      "Each design queries from its own achieved state. Reused indicator fixture; no design reselection.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
