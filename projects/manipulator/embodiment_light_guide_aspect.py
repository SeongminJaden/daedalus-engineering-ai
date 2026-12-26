"""One equal-perimeter forearm shape change on the reused two-mark light-guide task."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_lateral_rotor_commission as commissioning
from . import embodiment_light_guide_witness as prior

sim, io, base = prior.sim, prior.io, prior.base
SECTION = (50, 70, 3.5)
CONTROL = ("embodiment-light-guide-witness-v1.json",
           "660ab57ecfecc7923f099fdfed7301b1ce7c98131a0a2d617f5bd9869ae5d512")
ASPECT = ("embodiment-rivet-aspect-choice-v1.json",
          "7196fe91aa0fc5dad6ae0eb7906582affac20c4e1a575dcc8964caeedebf02b0")
PREP = ("embodiment-arch-commissioning-dynamics-v1.json",
        commissioning.PINS["embodiment-arch-commissioning-dynamics-v1.json"])


def phase_handoff(phase, gates, caps, mass):
    if io.digest(phase["trace"]) != phase["trace_sha256"]:
        raise ValueError("Invalid phase trace")
    if (not all(phase["checks"].get(k) is True for k in gates) or mass > caps["mass_kg"]
            or phase["peak_requested_nm"] > caps["requested_torque_nm"] or phase["stress_pa"] > caps["stress_pa"]):
        return None
    return {k: phase["trace"][-1][k] for k in base.STATE}


def attempt(arm, measure, state, goal, model, docs, trained, bank, identity, control):
    tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    delta = np.subtract(goal, tool)
    rows = trained["train_rows"] + model["body"]["synthetic_equivalents"]
    spacing = dict(goal_m=min(math.dist(goal, r["goal_m"]) for r in rows),
                   delta_m=min(math.dist(delta, r["delta_m"]) for r in rows))
    leg = dict(start=state, goal_m=goal, tool_m=tool, training_spacing_m=spacing,
               decision=None, run=None, ik=None, result=None)
    try:
        sim.axis.edge.reject_overlap(goal, tool, bank)
    except ValueError:
        return dict(leg, status="excluded_history")
    if min(spacing.values()) < sim.cube.SPACING_M:
        return dict(leg, status="excluded_training")
    old = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"], tool, goal)
    old = sim.axis.learned.infer(old, docs[sim.axis.learned.ARCHIVE.name]["model"], tool, goal)
    axis = sim.axis.learned.infer(old, docs[sim.axis.ARCHIVE.name]["model"], tool, goal)
    if axis is not old and axis["command_m"] is not None:
        axis = dict(axis, branch="axis_augmented_linear")
    action = base.adapter.query(model, sim.cube.extend(axis, trained["model"], tool, goal),
                                tool, goal, sim.cube.SPACING_M)
    execution = sim.rail.edge.execute(arm, state, goal, action, measure, identity["inertia_kg_m2"], control["limits"])
    outcome = base.disposition(execution["run"], state, identity, control["caps"])
    return leg | execution | dict(result=outcome,
                status=outcome["status"] if execution["run"] else execution["status"])


def audit():
    control = io.pinned(CONTROL)
    donor = io.pinned(prior.previous.COMMISSION)
    aspect = io.pinned(ASPECT)
    prep = io.pinned(PREP)
    fixture = io.pinned(base.adapter.EVALUATION)
    model = io.pinned(base.ADAPTER)["model"]
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {n: io.pinned((n, sha)) for n, sha in face["sources"].items()}
    bank = prior.exclusion_bank(docs, matched, trained, face, fixture)
    bc, geometry = sim.source.radial.bc, sim.source.transfer.wall
    arm = geometry.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), SECTION)
    props = geometry.properties(arm)
    old = control["identity"]
    mass = old["mass_kg"] - donor["properties"]["beam"]["mass_kg"] + props["beam"]["mass_kg"]
    identity = dict(drive=old["drive"], inertia_kg_m2=old["inertia_kg_m2"], mass_kg=mass,
                    arm_sha256=props["design_sha256"])
    if (list(SECTION[:2]) != aspect["cases"]["50x70x4"]["dimensions_mm"][:2] or old["arm_sha256"] != donor["properties"]["design_sha256"]
            or prep["limits"] != control["limits"] or model["sha256"] != control["model_sha256"]
            or model["body"]["parent_sha256"] != io.digest(trained["model"])
            or fixture["prequery_seal_sha256"] != control["fixture_seal"]
            or [prep["control_hz"], prep["plant_hz"]] != control["rates_hz"]
            or prep["payload_kg"] != control["payload_kg"] or prep["payload_kg"] != commissioning.loaded.MASS):
        raise ValueError("Incompatible geometry, protocol or policy")
    target = prep["cases"]["short"]
    start = {k: donor["movement"]["trace"][0][k] for k in base.STATE}
    if start["q_rad"] != target["start_q_rad"] or forward_kinematics(arm, target["target_q_rad"]).tool_position().tolist() != target["target_tcp_m"]:
        raise ValueError("Changed commissioning setup")
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    caps = control["caps"]
    state = start
    phases = {}
    for name, ticks, gates in [("movement", 64, commissioning.MOTION_GATES),
                               ("hold", 16, (*commissioning.MOTION_GATES, "terminal_joint", "terminal_speed", "tracking"))]:
        phases[name] = None
        if state is None:
            continue
        phase = commissioning.phase(arm, measure, state, target["target_q_rad"], target["target_tcp_m"],
                                    ticks, identity["inertia_kg_m2"], prep)
        if phase["checks"]["completed"] and phase["source_reference_sha256"] != donor[name]["source_reference_sha256"]:
            raise ValueError("Changed commissioning curve")
        phases[name] = phase
        state = phase_handoff(phase, gates, caps, mass)
    release = state
    goals = [[v / 1000 for v in g] for g in fixture["protocol"]["goals_mm"]]
    legs = []
    for goal in goals:
        if state is None:
            legs.append(dict(status="blocked", goal_m=goal, start=None, decision=None, run=None, result=None))
            continue
        leg = attempt(arm, measure, state, goal, model, docs, trained, bank, identity, control)
        legs.append(leg)
        state = leg["result"]["handoff"] if leg["result"] else None
    return dict(schema="daedalus.light_guide_aspect.v1", sources=dict([CONTROL, ASPECT, PREP, prior.previous.COMMISSION,
                base.adapter.EVALUATION, base.ADAPTER]), section_mm=SECTION, properties=props, identity=identity,
                fixture_seal=control["fixture_seal"], model_sha256=model["sha256"], caps=caps, limits=control["limits"],
                payload_kg=prep["payload_kg"], deadlines_s=control["deadlines_s"], rates_hz=control["rates_hz"],
                control_witness=control["summary"], commissioning=phases, release=release, legs=legs,
                route_passed=state is not None, scope="Exploratory synthetic section on reused fixture; sampled stock and beam.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
