"""Paired choice of commissioned arm section and a shared per-mark guide-rail deadline."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_guide_rail_gate_test as gate

io,source,sim,dev = gate.io,gate.source,gate.sim,gate.dev
CONTROL = ("embodiment-guide-rail-gate-test-v1.json","80cc2c90d3ad408bfb80c023f820259e68b175a9b815b211f53acf53b60e710c")
SECTIONS = ("40x80x3.56","50x70x3.5")


def choose(options,goals,deadline,section=None,ticks=None):
    eligible = []
    for o in options:
        if (section is not None and o["section"] != section) or (ticks is not None and o["ticks"] != ticks):
            continue
        if (o["ticks"]/32 <= deadline and [r["goal_m"] for r in o["marks"]] == goals and
                all(r["allowed"] is True and r["passed"] is True and r["trace_sha256"] for r in o["marks"])):
            eligible.append(o)
    return min(eligible,key=lambda o:(o["mass_kg"],o["ticks"],o["section"]))["id"] if eligible else None


def mark(goal,status,forecast,run,donor):
    result = dict(goal_m=goal,request_status=status,allowed=forecast["allow"] if forecast else None,
                  forecast_margins=forecast["margins"] if forecast else None,passed=None,trace_sha256=None,metrics=None)
    if not run:
        return result
    if io.digest(run["trace"]) != run["trace_sha256"] or any(run["trace"][0][k] != v for k,v in donor["release"].items()):
        raise ValueError("Changed achieved release or trace")
    metrics = dict(requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],tracking_m=run["trace"][-1]["error_m"],
                   min_gap_mm=run["min_gap_mm"],displacement_m=run["displacement_m"],clipped=run["clipped_commands"])
    passed = (all(run["checks"].get(k) is True for k in source.base.GATES)
              and metrics["requested_nm"] <= donor["caps"]["requested_torque_nm"] and metrics["stress_pa"] <= donor["caps"]["stress_pa"]
              and donor["identity"]["mass_kg"] <= donor["caps"]["mass_kg"])
    return dict(result,passed=passed,trace_sha256=run["trace_sha256"],metrics=metrics)


def audit():
    control,aspect,nominal,cable,drawer = map(io.pinned,(CONTROL,dev.ASPECT,source.NOMINAL,gate.prior.CABLE,gate.DRAWER))
    p = control["protocol"]
    goals = p["goals_m"]
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = gate.prior.history(nominal,trained,matched,face,docs,cable)
    bank = gate.prior.rack.ferrule.append_history(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for t in drawer["trials"]])
    axial = io.pinned(source.base.ADAPTER)["model"]
    diagonal = io.pinned(dev.replay.ADAPTER)["model"]
    train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+diagonal["body"]["added"]+cable["training_rows"]
    gaps = gate.prior.rack.separation(goals,bank,train)
    if (io.digest(p) != control["protocol_sha256"] or io.digest(bank) != control["history_sha256"] or
            io.digest(gaps) != io.digest(control["goal_spacing"]) or p["model_sha256"] != cable["model"]["sha256"]
            or p["identity"] != nominal["identity"] or p["release_sha256"] != io.digest(nominal["release"])
            or p["clocks"] != list(gate.CLOCKS) or p["payload_kg"] != aspect["payload_kg"] or aspect["payload_kg"] != gate.dynamics.loaded.MASS
            or p["clock_hz"] != aspect["rates_hz"] or p["limits"] != aspect["limits"] or p["caps"] != aspect["caps"]
            or any(aspect["identity"][k] != nominal["identity"][k] for k in ("drive","inertia_kg_m2"))):
        raise ValueError("Unmatched task, exclusions or physical protocol")
    state = {k:nominal["commissioning"]["movement"]["trace"][0][k] for k in source.base.STATE}
    for name in ("movement","hold"):
        phase = aspect["commissioning"][name]
        if any(phase["trace"][0][k] != v for k,v in state.items()) or phase["source_reference_sha256"] != nominal["commissioning"][name]["source_reference_sha256"]:
            raise ValueError("Changed commissioning reference or start")
        gates = source.parent.commissioning.MOTION_GATES
        if name == "hold":
            gates = (*gates,"tracking","terminal_joint","terminal_speed")
        state = source.parent.phase_handoff(phase,gates,p["caps"],aspect["identity"]["mass_kg"])
        if state is None:
            raise ValueError("Pinned released candidate does not reproduce")
    if state != aspect["release"]:
        raise ValueError("Unverified candidate release")
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(aspect["section_mm"]))
    if geo.properties(arm) != aspect["properties"]:
        raise ValueError("Wrong test plant")
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    prep = io.pinned(source.parent.PREP)
    if prep["limits"] != p["limits"]:
        raise ValueError("Changed position measurement limits")
    options = [dict(id=f"{name}/{n}",section=name,ticks=n,mass_kg=donor["identity"]["mass_kg"],marks=[])
               for name,donor in zip(SECTIONS,(nominal,aspect),strict=True) for n in gate.CLOCKS]
    candidate = []
    for i,goal in enumerate(goals):
        status = "eligible" if all(s["eligible"] for s in gaps) else "excluded_fixture"
        delta_gap = min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in train)
        if delta_gap < dev.replay.policy.SPACING:
            status = "excluded_training"
        try:
            sim.axis.edge.reject_overlap(goal,tool,bank)
        except ValueError:
            status = "excluded_history"
        decision = ik = None
        if status == "eligible":
            old = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            octant = sim.axis.learned.infer(old,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
            axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
            if axis is not octant and axis["command_m"] is not None:
                axis = dict(axis,branch="axis_augmented_linear")
            parent = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,dev.replay.policy.SPACING)
            decision = gate.prior.calibration.query(cable["model"],dev.replay.policy.extend(diagonal,parent,tool,goal),tool,goal)
            status = decision["status"]
            if decision["command_m"] is not None:
                ik = bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
                    status = "ik_failed"
        for j,n in enumerate(gate.CLOCKS):
            old = control["trials"][2*i+j]
            if (old["goal_m"],old["ticks"]) != (goal,n):
                raise ValueError("Mismatched control trial")
            row = mark(goal,old["request_status"],old["forecast"],old["ungated_run"],nominal)
            if row["passed"] != old["ungated_pass"]:
                raise ValueError("Control gates changed")
            options[j]["marks"].append(row)
            forecast = run = None
            if status == "issued":
                forecast = gate.predict(arm,state,ik["retarget_q_rad"],aspect,n)
                run = gate.dynamics.movement(arm,stock,state,ik["retarget_q_rad"],goal,n,aspect["identity"]["inertia_kg_m2"],prep)
            options[2+j]["marks"].append(mark(goal,status,forecast,run,aspect))
            candidate.append(dict(goal_m=goal,ticks=n,delta_gap_m=delta_gap,decision=decision,ik=ik,forecast=forecast,run=run))
    decisions = {}
    for deadline in (.5,1.):
        decisions[str(deadline)] = dict(joint=choose(options,goals,deadline),
                fixed_section={s:choose(options,goals,deadline,section=s) for s in SECTIONS},
                fixed_ticks={str(n):choose(options,goals,deadline,ticks=n) for n in gate.CLOCKS})
    return dict(schema="daedalus.guide_rail_section_schedule.v1",sources=dict([CONTROL,dev.ASPECT,source.NOMINAL,gate.prior.CABLE,
                gate.DRAWER,source.parent.PREP]),control_protocol_sha256=control["protocol_sha256"],goals_m=goals,model_sha256=p["model_sha256"],
                candidate_release=state,designs={k:dict(identity=d["identity"],release_sha256=io.digest(d["release"]))
                    for k,d in zip(SECTIONS,(nominal,aspect),strict=True)},caps=p["caps"],limits=p["limits"],payload_kg=p["payload_kg"],
                options=options,candidate_trials=candidate,decisions=decisions,
                scope="Selection on two reused independent guide-rail marks. Both must receive gate approval and pass measured checks at the same schedule.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
