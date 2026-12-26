"""Single sampled 3.59 mm wall on the commissioned 3.60 mm candidate's 150 g protocol."""
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission as commissioning
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_intermediate_wall as nominal

io,source,sim=nominal.io,nominal.source,nominal.sim
CONTROL=("embodiment-indicator-intermediate-wall-v1.json","fadf83d8d836dcd15a3a585644e2911ebf80834bffc84c1ee3c846b9ffb971fb")
SECTION=(40,80,3.59)


def audit():
    control,donor,prep=map(io.pinned,(CONTROL,source.NOMINAL,source.parent.PREP))
    task=control["task_protocol"]
    if (tuple(control["section_mm"])!=(40,80,3.60) or control["task_ticks"]!=nominal.TASK_TICKS or
            not control["result"]["assessment"]["passed"] or task["payload_kg"]!=commissioning.payload.MASS
            or task["payload_kg"]!=.150 or task["limits"]!=prep["limits"] or task["caps"]!=donor["caps"]):
        raise ValueError("Changed nominal protocol")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    base=bc._changed_forearm_length(bc.build_arm(),-.02)
    if geo.properties(geo.section_arm(base,nominal.SECTION))!=control["properties"]:
        raise ValueError("Changed reference section")
    arm=geo.section_arm(base,SECTION)
    props=geo.properties(arm)
    mass=control["identity"]["mass_kg"]+(props["beam"]["mass_kg"]-control["properties"]["beam"]["mass_kg"])
    identity=dict(control["identity"],arm_sha256=props["design_sha256"],mass_kg=mass)
    case=prep["cases"]["short"]
    state={k:control["phases"]["movement"]["run"]["trace"][0][k] for k in source.base.STATE}
    if (state["q_rad"]!=case["start_q_rad"] or state["reference_q_rad"]!=state["q_rad"] or state["qd_rad_s"]!=[0.]*6
            or forward_kinematics(arm,case["target_q_rad"]).tool_position().tolist()!=case["target_tcp_m"]):
        raise ValueError("Changed initial state or FK")
    task=dict(task,identity=identity)
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    phases={}
    for name,ticks in (("movement",64),("hold",16)):
        phases[name]=None
        if state is None:
            continue
        run=commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,identity["inertia_kg_m2"],prep)
        if any(run["trace"][0][k]!=v for k,v in state.items()):
            raise ValueError("State handoff failed")
        if run["checks"]["completed"] and run["source_reference_sha256"]!=control["phases"][name]["run"]["source_reference_sha256"]:
            raise ValueError("Different reference")
        gates=source.parent.commissioning.MOTION_GATES
        if name=="hold":
            gates=(*gates,"terminal_joint","terminal_speed","tracking")
        failures=[k for k in gates if run["checks"].get(k) is not True]
        for k,value in (("requested_torque_nm",run["peak_requested_nm"]),("stress_pa",run["stress_pa"]),("mass_kg",mass)):
            if value>task["caps"][k]:
                failures.append(k)
        state=source.parent.phase_handoff(run,gates,task["caps"],mass)
        phases[name]=dict(run=run,released=state is not None,failures=failures)
    result=nominal.attempt(arm,stock,state,task,prep,donor)
    return dict(schema="daedalus.indicator_lower_tolerance.v1",sources=dict([CONTROL,source.NOMINAL,source.parent.PREP]),
                section_mm=SECTION,offset_mm=-.01,identity=identity,properties=props,retained_choice=control["retained_choice"],
                task_protocol=task,task_ticks=nominal.TASK_TICKS,phases=phases,release=state,result=result,
                nominal_assessment=control["result"]["assessment"],scope="One lower-wall sample, independent 150 g commissioning, "
                "unchanged 64-tick task and gates. No manufacturing tolerance distribution or interval qualification.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
