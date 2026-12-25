"""Fully commission one 3.6 mm short forearm and replay the fixed AK80 focus task."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_focus_ladder_wall_tolerance as wall
from . import embodiment_lateral_rotor_commission as commissioning

ladder=wall.ladder
source,rail,axis,cube=ladder.source,ladder.rail,ladder.axis,ladder.cube
SHA="24b17f8bd8f25832ba91a233e3073f713c63f5c84a061142440a8f843eb9f91f"
ARCHIVE=wall.ARCHIVE.with_name("embodiment-focus-ladder-thick-replay-v1.json")
PART="cubemars_ak80_64_kv80"


def boundary(run,gates):
    if run is None:
        return None
    if source.digest(run["trace"])!=run["trace_sha256"]:
        raise ValueError("Broken trace")
    if not all(run["checks"].get(k) is True for k in gates):
        return None
    return {k:run["trace"][-1][k] for k in rail.STATE}


def audit():
    pin=source.radial.previous.pinned
    fixed=pin(wall.ARCHIVE,SHA)
    parent=pin(ladder.ARCHIVE,fixed["source_sha256"])
    spec=pin(ladder.PROTOCOL,parent["protocol_sha256"])
    _,_,matched,trained,face=ladder.gasket.sealed_inputs()
    docs={n:pin(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    control=docs["embodiment-lateral-rotor-commission-v1.json"]
    prep_name="embodiment-arch-commissioning-dynamics-v1.json"
    prep=pin(ARCHIVE.with_name(prep_name),control["sources"][prep_name])
    nominal=parent["task"]["cases"][PART]
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm=source.transfer.wall.section_arm(donor,(40,80,3.6))
    props=source.transfer.wall.properties(arm)
    inertia=nominal["rotor_inertia_kg_m2"]
    start={k:control["movement"]["trace"][0][k] for k in rail.STATE}
    target=prep["cases"]["short"]
    limits=prep["limits"]
    if (props!=fixed["geometry"]["3.6"] or fixed["geometry"]["3.5"]["design_sha256"]!=control["design_sha256"]
            or control["inertia_kg_m2"]!=inertia or limits!=parent["limits"] or start["q_rad"]!=target["start_q_rad"]
            or [control[k]["trace_sha256"] for k in ("movement","hold")]!=nominal["commissioning_traces"]
            or prep["payload_kg"]!=spec["payload_kg"] or source.digest(trained["model"])!=spec["policy_sha256"]
            or forward_kinematics(arm,target["target_q_rad"]).tool_position().tolist()!=target["target_tcp_m"]):
        raise ValueError("Unmatched geometry, commissioning or policy")
    measure=rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    move=commissioning.phase(arm,measure,start,target["target_q_rad"],target["target_tcp_m"],64,inertia,prep)
    after_move=boundary(move,commissioning.MOTION_GATES)
    hold=commissioning.phase(arm,measure,after_move,target["target_q_rad"],target["target_tcp_m"],16,inertia,prep) if after_move else None
    for phase,original in ((move,control["movement"]),(hold,control["hold"])):
        if phase and phase["checks"]["completed"] and phase["source_reference_sha256"]!=original["source_reference_sha256"]:
            raise ValueError("Changed commissioning reference")
    release=boundary(hold,(*commissioning.MOTION_GATES,"tracking","terminal_joint","terminal_speed"))
    radial=docs[source.radial.ARCHIVE.name]["model"]
    earlier=docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant,axis_model=(docs[m.ARCHIVE.name]["model"] for m in (axis.learned,axis))
    known=[{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if axis.edge.coordinates(g)]
    gasket_result=pin(ladder.gasket.ARCHIVE,parent["previous_task_sha256"])
    bank=axis.edge.exclusions([*docs.values(),known,matched,trained,face,gasket_result])
    if source.digest(bank)!=parent["exclusion_bank_sha256"]:
        raise ValueError("Changed task exclusion bank")
    def step(state,goal):
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        axis.edge.reject_overlap(goal,tool,bank)
        gap=cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
        base=axis.learned.adapter.infer(radial,earlier,tool,goal)
        octant_result=axis.learned.infer(base,octant,tool,goal)
        original=axis.learned.infer(octant_result,axis_model,tool,goal)
        if original is not octant_result and original["command_m"] is not None:
            original=dict(original,branch="axis_augmented_linear")
        decision=cube.extend(original,trained["model"],tool,goal)
        outcome=rail.edge.execute(arm,state,goal,decision,measure,inertia,limits)
        return dict(outcome,request=dict(tool_xyz=tool,goal_xyz=goal),training_separation=gap)
    goals=[s["goal_m"] for s in spec["sites"]]
    legs=ladder.replay.prior.probe.ordered(release,goals,step)
    comparison=[]
    for new,old,predicted in zip(legs,nominal["modes"]["adapted"]["legs"],fixed["cases"][PART]["legs"],strict=True):
        run=(new["outcome"] or {}).get("run")
        old_run=old["outcome"]["run"]
        if old_run["trace_sha256"]!=predicted["trace_sha256"]:
            raise ValueError("Unmatched fixed-load comparison")
        comparison.append(dict(status=new["status"],nominal_trace_sha256=old_run["trace_sha256"],
                               nominal_peak_torque_nm=old_run["peak_requested_nm"],nominal_peak_stress_pa=old_run["stress_pa"],
                               fixed_load_peak_stress_pa=predicted["gauges"]["3.6"]["stress"]["stress_pa"],
                               replay_peak_torque_nm=run["peak_requested_nm"] if run else None,
                               replay_peak_stress_pa=run["stress_pa"] if run else None))
    return dict(schema="daedalus.focus_ladder_thick_replay.v1",scope="one reused simulated task; uniform inward 3.6 mm wall",
                source_sha256=SHA,nominal_replay_sha256=fixed["source_sha256"],protocol_sha256=parent["protocol_sha256"],
                policy_sha256=spec["policy_sha256"],part=PART,properties=props,task_sha256=parent["task"]["task_sha256"],
                mass_kg=nominal["mass_kg"]+props["beam"]["mass_kg"]-fixed["geometry"]["3.5"]["beam"]["mass_kg"],
                limits=limits,movement=move,hold=hold,release=release,release_sha256=source.digest(release) if release else None,
                legs=legs,comparison=comparison)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
