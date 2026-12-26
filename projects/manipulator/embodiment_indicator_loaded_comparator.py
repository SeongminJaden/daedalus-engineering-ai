"""Test the lighter registered candidate on the selected arm's loaded commissioning and task schedule."""
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission as commissioning
from . import embodiment_indicator_loaded_commission as selected

io,source,sim=selected.io,selected.source,selected.sim
CONTROL=("embodiment-indicator-loaded-commission-v1.json","06a1ab61c01d7299edb012d60b50efa7db112a6ec959b228443f13290f2fcaa6")
SECTION=(40,80,3.56)


def audit():
    control,old,donor,prep=map(io.pinned,(CONTROL,selected.CONTROL,source.NOMINAL,source.parent.PREP))
    registration=old["receipt"]
    if (old["receipt_sha256"]!=io.digest(registration) or control["payload_kg"]!=commissioning.payload.MASS
            or registration["payload_kg"]!=control["payload_kg"] or control["payload_kg"]!=.150 or
            registration["selected_ticks"]!=48 or tuple(donor["section_mm"])!=SECTION or control["target_m"]!=registration["goal_m"]
            or control["identity"]!=registration["identity"] or control["rates_hz"]!=[32,256]
            or donor["caps"]!=control["caps"] or donor["limits"]!=control["limits"] or prep["limits"]!=control["limits"]
            or donor["identity"]["inertia_kg_m2"]!=control["identity"]["inertia_kg_m2"]):
        raise ValueError("Different design pair or task")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),SECTION)
    case=prep["cases"]["short"]
    if geo.properties(arm)!=donor["properties"] or forward_kinematics(arm,case["target_q_rad"]).tool_position().tolist()!=case["target_tcp_m"]:
        raise ValueError("Wrong comparison plant or commissioning target")
    ident=donor["identity"]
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
    result=selected.attempt(arm,stock,state,task,prep,donor)
    return dict(schema="daedalus.indicator_loaded_comparator.v1",sources=dict([CONTROL,selected.CONTROL,source.NOMINAL,source.parent.PREP]),
                retained_choice=control["identity"],control_assessment=control["task"]["assessment"],control_release_sha256=io.digest(control["release"]),
                identity=ident,section_mm=SECTION,task_protocol=task,phases=phases,release=state,result=result,
                scope="Paired 150 g commissioning from the same folded rest. Identical 64/16/48 clocks and gates. "
                      "Each design queries from its own achieved state. Reused indicator fixture; no design reselection.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
