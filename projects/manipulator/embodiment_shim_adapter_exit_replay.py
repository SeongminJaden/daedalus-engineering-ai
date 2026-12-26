"""Replay a frozen adapter's supported exit from the deployed controller's achieved state."""
import hashlib
import json


from . import embodiment_shim_demo_interpolator as adapter

ADAPTER_SHA="1b3f02c9c8286e3b996df0b554b424737d01a297c830f085f41420f21176b349"
DONOR_SHA="a4faaf8d0c2e8f7202e1bf5382906f6f40833339f7b641700abc947a26436526"


def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("Changed source: "+path.name)
    return json.loads(raw)


def audit():
    from core.assembly import forward_kinematics
    from . import embodiment_shim_carrier_transfer as donor
    frozen=pinned(adapter.ARCHIVE,ADAPTER_SHA)
    source=pinned(donor.ARCHIVE,DONOR_SHA)
    geometry=pinned(donor.geometry.ARCHIVE,donor.GEOMETRY_SHA)
    limits=source["receipt"]["body"]
    model=frozen["models"]["rotated"]
    original=frozen["models"]["original"]
    if frozen["model_seal_sha256"]!=adapter.dataset.digest({k:m["sha256"] for k,m in frozen["models"].items()}):
        raise ValueError("Frozen adapter identity mismatch")
    base=donor.source.radial.bc
    arm=donor.source.transfer.wall.section_arm(base._changed_forearm_length(base.build_arm(),-.02),(40,80,4.1))
    if (donor.source.transfer.wall.properties(arm)!=geometry["properties"]
        or source["release"]!=geometry["release"] or limits["geometry_study_sha256"]!=donor.GEOMETRY_SHA):
        raise ValueError("Different arm or release")
    entry,exit_leg=source["legs"]
    release=source["release"]
    entry_tool=forward_kinematics(arm,release["q_rad"]).tool_position().tolist()
    entry_actions=[adapter.infer(m,entry_tool,entry["goal_m"]) for m in (original,model)]
    if any(p["command_m"] is not None for p in entry_actions):
        raise ValueError("Entry abstention control changed")
    state=donor.control16.terminal(entry,release,16)
    if state is None or state!=exit_leg["start"]:
        raise ValueError("Missing qualifying donor handoff")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal=exit_leg["goal_m"]
    prediction=adapter.infer(model,tool,goal)
    archived=next(r for r in frozen["results"] if r["wall_mm"]=="4.1")["marks"][1]
    if (archived["request"]!={"tool_xyz":tool,"goal_xyz":goal} or prediction!=archived["predictions"]["rotated"]
        or archived["observed_trace_sha256"]!=exit_leg["run"]["trace_sha256"]):
        raise ValueError("Request or trace lineage mismatch")
    if prediction["command_m"] is None:
        raise ValueError("Pinned issued exit unavailable")
    ik=base.solve_position(arm,prediction["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
    if ik!=exit_leg["ik"] or not ik["within_joint_limits"] or ik["position_status"]!="reached":
        raise ValueError("Deterministic IK parity failure")
    heavy=pinned(donor.payload_trial.ARCHIVE,donor.HEAVY_SHA)
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pinned(donor.ARCHIVE.with_name(name),donor.prep.commission.PINS[name])
    if protocol["limits"]!=limits["limits"] or heavy["test_payload_kg"]!=limits["task"]["payload_kg"]:
        raise ValueError("Plant protocol differs")
    measure=donor.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=donor.payload_trial.movement(arm,arm,measure,state,ik["retarget_q_rad"],goal,16,
        heavy["rotor_inertia_kg_m2"],protocol,mass=.2)
    if run!=exit_leg["run"]:
        raise ValueError("Conditional replay diverged from identical-command control")
    physical,state_out=donor.design.prior.phase(run,state,16,donor.design.prior.MARK)
    caps=limits["selection_caps"]
    return dict(schema="daedalus.shim_adapter_conditional_exit.v1",sources=dict(adapter=ADAPTER_SHA,donor=DONOR_SHA,
                assembly=limits["design_sha256"],geometry_archive=donor.GEOMETRY_SHA,loaded_protocol=donor.HEAVY_SHA),
                model_sha256=model["sha256"],autonomous_entry=entry_actions,autonomous_exit="blocked_after_entry_abstention",
                autonomous_executed_marks=0,required_marks=2,
                conditional_exit=dict(origin="achieved deployed radial entry", donor_entry_trace_sha256=entry["run"]["trace_sha256"],
                    start_sha256=adapter.dataset.digest(state), command=prediction, goal_m=goal,ik_sha256=adapter.dataset.digest(ik),
                    command_identical_to_donor=prediction["command_m"]==exit_leg["policy"]["command_m"],physical=physical,
                    torque_margin_nm=caps["requested_nm"]-run["peak_requested_nm"],stress_margin_pa=caps["stress_pa"]-run["stress_pa"],
                    clipped_commands=run["clipped_commands"],checks=run["checks"],stock_sha256=run["stock_sha256"],
                    terminal_state_sha256=adapter.dataset.digest(state_out) if state_out else None,
                    full_run_sha256=adapter.dataset.digest(run)),hardware=None)


if __name__=="__main__":
    print(adapter.dataset.encoded(audit()),end="")
