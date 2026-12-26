"""Evaluate two discrete as-built walls on the sealed light-guide commissioning and task."""
from core.assembly import forward_kinematics
from . import embodiment_light_guide_intermediate as nominal

io, base, sim = nominal.io, nominal.base, nominal.sim
parent = nominal.parent
NOMINAL = ("embodiment-light-guide-intermediate-v1.json",
           "f8674cdf037aa256f09af3a696d75d690148c2138e7388ba064e26fc69caa8d6")
WALLS = (3.55, 3.57)


def replay(wall_mm, reference, prep, model, docs, trained, bank):
    if wall_mm not in WALLS:
        raise ValueError("Wall outside the two registered cases")
    bc, geometry = sim.source.radial.bc, sim.source.transfer.wall
    donor = bc._changed_forearm_length(bc.build_arm(), -.02)
    arm = geometry.section_arm(donor, (40, 80, wall_mm))
    props = geometry.properties(arm)
    ref_props = reference["properties"]
    if geometry.properties(geometry.section_arm(donor, tuple(reference["section_mm"]))) != ref_props:
        raise ValueError("Nominal geometry changed")
    mass = reference["identity"]["mass_kg"] + (props["beam"]["mass_kg"] - ref_props["beam"]["mass_kg"])
    identity = {**reference["identity"], "arm_sha256": props["design_sha256"], "mass_kg": mass}
    state = {k: reference["commissioning"]["movement"]["trace"][0][k] for k in base.STATE}
    target = prep["cases"]["short"]
    if (target["start_q_rad"] != state["q_rad"] or
            forward_kinematics(arm, target["target_q_rad"]).tool_position().tolist() != target["target_tcp_m"]):
        raise ValueError("Commissioning target or rest differs")
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    phases = {}
    for name, ticks in (("movement", 64), ("hold", 16)):
        phases[name] = None
        if state is None:
            continue
        phase = parent.commissioning.phase(arm, measure, state, target["target_q_rad"], target["target_tcp_m"],
                                           ticks, identity["inertia_kg_m2"], prep)
        if phase["checks"]["completed"] and phase["source_reference_sha256"] != reference["commissioning"][name]["source_reference_sha256"]:
            raise ValueError("Different commissioning clock or reference")
        gates = parent.commissioning.MOTION_GATES
        if name == "hold":
            gates = (*gates, "terminal_joint", "terminal_speed", "tracking")
        state = parent.phase_handoff(phase, gates, reference["caps"], mass)
        phases[name] = phase
    release = state
    legs = []
    for original in reference["legs"]:
        goal = original["goal_m"]
        if state is None:
            legs.append(dict(status="blocked", goal_m=goal, start=None, result=None, decision=None, run=None))
            continue
        leg = parent.attempt(arm, measure, state, goal, model, docs, trained, bank, identity, reference)
        legs.append(leg)
        state = leg["result"]["handoff"] if leg["result"] else None
    return dict(wall_mm=wall_mm, identity=identity, properties=props, commissioning=phases, release=release,
                legs=legs, route_passed=state is not None)


def audit():
    ref = io.pinned(NOMINAL)
    required = (parent.PREP, base.ADAPTER, base.adapter.EVALUATION)
    if any(ref["sources"].get(k) != v for k, v in required):
        raise ValueError("Changed nominal source lineage")
    prep, adapter, fixture = map(io.pinned, required)
    model = adapter["model"]
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    bank = parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    goals = [[mm/1000 for mm in xyz] for xyz in fixture["protocol"]["goals_mm"]]
    if (not ref["route_passed"] or ref["section_mm"] != [40, 80, 3.56] or
            tuple(ref["rates_hz"]) != (prep["control_hz"], prep["plant_hz"]) or ref["limits"] != prep["limits"] or
            ref["payload_kg"] != prep["payload_kg"] or ref["payload_kg"] != parent.commissioning.loaded.MASS or
            ref["caps"] != fixture["caps"] or ref["deadlines_s"] != [.5, 1.] or
            [leg["goal_m"] for leg in ref["legs"]] != goals or model["sha256"] != ref["model_sha256"] or
            model["body"]["parent_sha256"] != io.digest(trained["model"]) or
            ref["fixture_seal"] != fixture["prequery_seal_sha256"]):
        raise ValueError("Incompatible nominal task, controller or policy")
    cases = [replay(w, ref, prep, model, docs, trained, bank) for w in WALLS]
    return dict(schema="daedalus.light_guide_wall_variation.v1", sources=dict([NOMINAL, *required]),
                nominal_trace_sha256=[l["run"]["trace_sha256"] for l in ref["legs"]], nominal_route_passed=True,
                caps=ref["caps"], limits=ref["limits"], payload_kg=ref["payload_kg"], deadlines_s=ref["deadlines_s"],
                rates_hz=ref["rates_hz"], fixture_seal=ref["fixture_seal"], model_sha256=ref["model_sha256"],
                cases=cases, all_sampled_walls_pass=all(c["route_passed"] for c in cases),
                scope="Discrete synthetic geometric samples with matched as-built plants and controllers on a reused fixture.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
