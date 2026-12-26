"""Second light-guide mark with a verified 3.6 mm entry handoff and sealed policy."""
import math

import numpy as np
from core.assembly import forward_kinematics

from . import embodiment_bayonet_socket_transfer as sim
from . import embodiment_light_guide_own_release as previous

base = previous.base
io = previous.io
ENTRY = ("embodiment-light-guide-own-release-v1.json",
         "8eae5e090ccf37e3b4b4523f387c22336ea59b88c088b8ae15380f31311ae404")


def achieved_start(entry, identity, caps):
    if entry["status"] != "passed":
        return None
    result = base.disposition(entry["entry"]["run"], entry["release"], identity, caps)
    if result != entry["result"]:
        raise ValueError("Entry gates or recorded handoff differ")
    return result["handoff"]


def exclusion_bank(docs, matched, trained, face, fixture):
    history_sources = [(sim.development.collar.experiment.ARCHIVE.name, sim.development.collar.RESULT_SHA),
                       (sim.focus.ARCHIVE.name, sim.history.FOCUS_SHA),
                       (sim.focus.gasket.ARCHIVE.name, sim.focus.pooled.gasket.RESULT_SHA)]
    goals = [{"goal_m": g} for doc in docs.values() for g in doc.get("goals", [])
             if sim.axis.edge.coordinates(g)]
    historical = sim.axis.edge.exclusions([*docs.values(), goals, matched, trained, face,
                                            *map(io.pinned, history_sources)])
    donor = io.pinned(base.adapter.fixture.BAYONET)
    added = sim.axis.edge.exclusions([donor])
    bank = [sorted(set(a).union(b)) for a, b in zip(historical, added, strict=True)]
    if io.digest(bank) != fixture["bank_sha256"]:
        raise ValueError("Historical exclusion bank changed")
    return bank


def audit():
    entry = io.pinned(ENTRY)
    control = io.pinned(previous.CONTROL)
    fixture = io.pinned(base.adapter.EVALUATION)
    adapter = io.pinned(base.ADAPTER)["model"]
    spec = fixture["protocol"]
    identity = control["identity"]
    caps = control["caps"]
    if (entry["fixture_seal"] != fixture["prequery_seal_sha256"] or
            entry["model_sha256"] != io.digest(adapter["body"]) or
            entry["commissioned_design_sha256"] != identity["arm_sha256"] or entry["caps"] != caps or
            (spec["control_hz"], spec["plant_hz"], spec["deadlines_s"]) != (32, 256, [.5, 1.])):
        raise ValueError("Changed policy, design, caps or task")
    state = achieved_start(entry, identity, caps)
    goal = [v / 1000 for v in spec["goals_mm"][1]]
    report = dict(schema="daedalus.light_guide_witness.v1", sources=dict([ENTRY, previous.CONTROL,
                  base.ADAPTER, base.adapter.EVALUATION]), identity=identity, caps=caps, limits=control["limits"],
                  fixture_seal=entry["fixture_seal"], model_sha256=entry["model_sha256"],
                  payload_kg=spec["payload_kg"], rates_hz=[32, 256], deadlines_s=spec["deadlines_s"],
                  entry_trace_sha256=entry["summary"]["trace_sha256"] if state else None,
                  start=state, goal_m=goal, decision=None, witness=None, summary=None, result=None)
    if state is None:
        return dict(report, status="blocked_by_entry")
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {n: io.pinned((n, sha)) for n, sha in face["sources"].items()}
    bank = exclusion_bank(docs, matched, trained, face, fixture)
    bc = sim.source.radial.bc
    arm = sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02),
                                               previous.conditional.SECTIONS[1])
    if (sim.source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"] or
            io.digest(trained["model"]) != adapter["body"]["parent_sha256"]):
        raise ValueError("Different plant or parent policy")
    tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    delta = np.subtract(goal, tool)
    rows = trained["train_rows"] + adapter["body"]["synthetic_equivalents"]
    spacing = dict(goal_m=min(math.dist(goal, r["goal_m"]) for r in rows),
                   delta_m=min(math.dist(delta, r["delta_m"]) for r in rows))
    report.update(tool_m=tool, delta_m=delta.tolist(), training_spacing_m=spacing,
                  spacing_limit_m=sim.cube.SPACING_M, bank_sha256=fixture["bank_sha256"])
    try:
        sim.axis.edge.reject_overlap(goal, tool, bank)
    except ValueError as exc:
        return dict(report, status="excluded_history", reason=str(exc))
    if min(spacing.values()) < sim.cube.SPACING_M:
        return dict(report, status="excluded_training")

    decision = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                    docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"], tool, goal)
    decision = sim.axis.learned.infer(decision, docs[sim.axis.learned.ARCHIVE.name]["model"], tool, goal)
    axial = sim.axis.learned.infer(decision, docs[sim.axis.ARCHIVE.name]["model"], tool, goal)
    if axial is not decision and axial["command_m"] is not None:
        axial = dict(axial, branch="axis_augmented_linear")
    parent = sim.cube.extend(axial, trained["model"], tool, goal)
    decision = base.adapter.query(adapter, parent, tool, goal, sim.cube.SPACING_M)
    report["decision"] = decision
    if decision["command_m"] is None:
        return dict(report, status=decision["status"])
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    witness = sim.rail.edge.execute(arm, state, goal, decision, measure, identity["inertia_kg_m2"], control["limits"])
    result = base.disposition(witness["run"], state, identity, caps)
    summary = previous.conditional.summary(witness["run"], result, identity["mass_kg"]) if witness["run"] else None
    return dict(report, witness=witness, result=result, summary=summary,
                status=result["status"] if summary else witness["status"])


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
