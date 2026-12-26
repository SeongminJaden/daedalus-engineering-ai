"""Independently commission one 3.56 mm candidate and gate the two light-guide marks."""
from core.assembly import forward_kinematics
from . import embodiment_light_guide_aspect as parent

io, base, sim = parent.io, parent.base, parent.sim
SECTION = (40, 80, 3.56)


def audit():
    control = io.pinned(parent.CONTROL)
    commission = io.pinned(parent.prior.previous.COMMISSION)
    thin_source = parent.prior.previous.conditional.SOURCE
    thin = io.pinned(thin_source)
    prep = io.pinned(parent.PREP)
    fixture = io.pinned(base.adapter.EVALUATION)
    sealed = io.pinned(base.ADAPTER)
    model = sealed["model"]
    caps = control["caps"]
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {key: io.pinned((key, sha)) for key, sha in face["sources"].items()}
    bank = parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    old = control["identity"]
    bc, wall = sim.source.radial.bc, sim.source.transfer.wall
    donor = bc._changed_forearm_length(bc.build_arm(), -.02)
    arm = wall.section_arm(donor, SECTION)
    props = wall.properties(arm)
    old_props = commission["properties"]
    if (wall.properties(wall.section_arm(donor, (40, 80, 3.6))) != old_props or
            old_props["design_sha256"] != old["arm_sha256"] or
            old["mass_kg"] != commission["mass_kg"] or thin["caps"] != caps or
            old["drive"] != commission["part"] or sealed["fixture_seal"] != control["fixture_seal"] or
            model["sha256"] != control["model_sha256"] or model["body"]["parent_sha256"] != io.digest(trained["model"]) or
            thin["fixture_seal"] != fixture["prequery_seal_sha256"] or thin["fixture_seal"] != sealed["fixture_seal"] or
            prep["limits"] != control["limits"] or prep["payload_kg"] != control["payload_kg"] or
            prep["payload_kg"] != parent.commissioning.loaded.MASS or
            [prep["control_hz"], prep["plant_hz"]] != control["rates_hz"]):
        raise ValueError("Incompatible controls, physical protocol or frozen policy")
    mass = old["mass_kg"] - old_props["beam"]["mass_kg"] + props["beam"]["mass_kg"]
    identity = dict(drive=old["drive"], inertia_kg_m2=old["inertia_kg_m2"],
                    mass_kg=mass, arm_sha256=props["design_sha256"])
    state = {key: commission["movement"]["trace"][0][key] for key in base.STATE}
    target = prep["cases"]["short"]
    if (state["q_rad"] != target["start_q_rad"] or
            forward_kinematics(arm, target["target_q_rad"]).tool_position().tolist() != target["target_tcp_m"]):
        raise ValueError("Different initial state or commissioning target")
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    phases = {}
    for name, ticks in (("movement", 64), ("hold", 16)):
        phases[name] = None
        if state is None:
            continue
        phase = parent.commissioning.phase(arm, measure, state, target["target_q_rad"], target["target_tcp_m"],
                                           ticks, identity["inertia_kg_m2"], prep)
        gates = parent.commissioning.MOTION_GATES
        if name == "hold":
            gates = (*gates, "terminal_joint", "terminal_speed", "tracking")
        if phase["checks"]["completed"] and phase["source_reference_sha256"] != commission[name]["source_reference_sha256"]:
            raise ValueError("Changed reference trajectory")
        phases[name] = phase
        state = parent.phase_handoff(phase, gates, caps, mass)
    release = state
    legs = []
    for goal_mm in fixture["protocol"]["goals_mm"]:
        goal = [x / 1000 for x in goal_mm]
        if state is None:
            legs.append(dict(goal_m=goal, status="blocked", start=None, decision=None, run=None, result=None))
            continue
        leg = parent.attempt(arm, measure, state, goal, model, docs, trained, bank, identity, control)
        legs.append(leg)
        state = leg["result"]["handoff"] if leg["result"] else None
    return dict(schema="daedalus.light_guide_intermediate.v1", section_mm=SECTION, identity=identity, properties=props,
                sources=dict([thin_source, parent.CONTROL, parent.PREP, parent.prior.previous.COMMISSION,
                              base.ADAPTER, base.adapter.EVALUATION]), fixture_seal=sealed["fixture_seal"],
                model_sha256=model["sha256"], caps=caps, limits=control["limits"], rates_hz=control["rates_hz"],
                deadlines_s=control["deadlines_s"], payload_kg=prep["payload_kg"], commissioning=phases,
                release=release, legs=legs, route_passed=state is not None,
                control_stress_3_5_pa=thin["entry"]["run"]["stress_pa"],
                control_witness_torque_3_6_nm=control["summary"]["peak_requested_nm"],
                scope="One hypothetical intermediate wall on reused synthetic task; manufacturability and tolerance unassessed.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
