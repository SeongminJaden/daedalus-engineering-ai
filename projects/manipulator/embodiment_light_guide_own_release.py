"""First light-guide mark from the revised AK80 arm's independently commissioned release."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_light_guide_midgauge_entry as conditional

base=conditional.baseline
io=base.adapter.io
CONTROL=("embodiment-light-guide-midgauge-entry-v1.json","0a99f24320788fe7d3ccf4e771b4f7b25979e3dd63230d41b8debfdb81181c42")
COMMISSION=("embodiment-focus-ladder-thick-replay-v1.json","03b23cff9130b7c7a3e9c16368be73035076960f0b54acadfc380f92385e23e7")
MOTION=("completed","unclipped","stock","stress_pa","displacement_m")


def released(archive, folded, caps):
    state=folded
    for name,ticks,required in [("movement",64,MOTION),("hold",16,(*MOTION,"terminal_joint","terminal_speed","tracking"))]:
        run=archive[name]
        if run is None:
            return None
        trace=run["trace"]
        if (io.digest(trace)!=run["trace_sha256"] or run["ticks"]!=ticks or
                any(trace[0][k]!=state[k] for k in base.STATE)):
            raise ValueError("Broken commissioning trace or state handoff")
        if not (all(run["checks"].get(k) is True for k in required) and run["peak_requested_nm"]<=caps["requested_torque_nm"]
                and run["stress_pa"]<=caps["stress_pa"] and archive["mass_kg"]<=caps["mass_kg"]):
            return None
        if trace[-1]["tick"]!=ticks:
            raise ValueError("Incomplete commissioning clock")
        state={k:trace[-1][k] for k in base.STATE}
    if state!=archive["release"] or io.digest(state)!=archive["release_sha256"]:
        raise ValueError("Unverified commissioning release")
    return state


def audit():
    from . import embodiment_bayonet_socket_transfer as sim
    from . import embodiment_focus_ladder_thick_replay as commission
    control=io.pinned(CONTROL)
    source=io.pinned(COMMISSION)
    fixture=io.pinned(base.adapter.EVALUATION)
    sealed=io.pinned(base.ADAPTER)
    ident=control["identity"]
    caps=control["caps"]
    layout=io.pinned((commission.ladder.ARCHIVE.name,source["nominal_replay_sha256"]))
    spec=io.pinned((commission.ladder.PROTOCOL.name,source["protocol_sha256"]))
    _,_,_,trained,face=sim.focus.gasket.sealed_inputs()
    docs={name:io.pinned((name,sha)) for name,sha in face["sources"].items()}
    original=docs["embodiment-lateral-rotor-commission-v1.json"]
    folded={k:original["movement"]["trace"][0][k] for k in base.STATE}
    if (source["properties"]!=control["candidate_properties"] or
        source["part"]!=ident["drive"] or source["mass_kg"]!=ident["mass_kg"] or
        layout["task"]["cases"][ident["drive"]]["rotor_inertia_kg_m2"]!=ident["inertia_kg_m2"] or
        spec["payload_kg"]!=control["payload_kg"] or source["limits"]!=control["limits"]
        or control["adapter_sha256"]!=sealed["model"]["sha256"] or source["policy_sha256"]!=io.digest(trained["model"])
        or control["fixture_seal"]!=fixture["prequery_seal_sha256"]):
        raise ValueError("Different commissioning design, drive, physical protocol or policy")
    state=released(source,folded,caps)
    report=dict(schema="daedalus.light_guide_own_release.v1",sources=dict([CONTROL,COMMISSION,base.ADAPTER,base.adapter.EVALUATION]),
                commissioned_design_sha256=ident["arm_sha256"],model_sha256=sealed["model"]["sha256"],
                commissioning={n:{k:source[n][k] for k in ("checks","trace_sha256","stress_pa","peak_requested_nm","ticks")}
                               if source[n] else None for n in ("movement","hold")},fixture_seal=control["fixture_seal"],
                donor_release_sha256=io.digest(control["start"]),release=state,release_sha256=io.digest(state) if state else None,
                conditional_entry=control["candidate"],caps=caps,entry=None,result=None,witness=None,
                scope="Archived independent commissioning; one synthetic entry, no witness query or motion.")
    if state is None:
        return dict(report,status="blocked_commissioning")
    bc=sim.source.radial.bc
    arm=sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),conditional.SECTIONS[1])
    if sim.source.transfer.wall.properties(arm)!=source["properties"]:
        raise ValueError("Wrong actual plant")
    goal=sealed["goal_m"]
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    shift=math.dist(tool,fixture["tool_start_m"])
    gap=fixture["nearest_entry_history_delta_m"]-shift
    report.update(tool_start_m=tool,tool_shift_m=shift,history_delta_lower_bound_m=gap)
    if gap<=math.sqrt(3)*1e-12:
        return dict(report,status="historical_displacement_clearance_unproven")
    try:
        sim.cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
    except ValueError:
        return dict(report,status="excluded_training")
    decision=sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
    decision=sim.axis.learned.infer(decision,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
    axial=sim.axis.learned.infer(decision,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
    if axial is not decision and axial["command_m"] is not None:
        axial=dict(axial,branch="axis_augmented_linear")
    parent=sim.cube.extend(axial,trained["model"],tool,goal)
    action=base.adapter.query(sealed["model"],parent,tool,goal,sim.cube.SPACING_M)
    measure=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=sim.rail.edge.execute(arm,state,goal,action,measure,ident["inertia_kg_m2"],source["limits"])
    result=base.disposition(run["run"],state,ident,caps)
    return dict(report,status=result["status"] if run["run"] else run["status"],entry=run,result=result,
                summary=conditional.summary(run["run"],result,ident["mass_kg"]) if run["run"] else None)


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
