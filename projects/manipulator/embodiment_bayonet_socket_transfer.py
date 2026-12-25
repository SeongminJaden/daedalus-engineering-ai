"""Seal drive choices from five observed families, then execute a new ordered alignment task."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_drive_family_folds as history
from . import embodiment_five_family_drive_folds as development

focus = history.focus
source, axis, cube, rail = focus.source, focus.axis, focus.cube, focus.rail
ARCHIVE = focus.ARCHIVE.with_name("embodiment-bayonet-socket-transfer-v1.json")
DEVELOPMENT_SHA = "bb8fb67439aa3348f463905b5e664e00e063192b3a2f314a1cba2ebd44f4da3d"
MARKS = [[.448, .172, .034], [.457, .183, .026]]
PROTOCOL = dict(family="bayonet_socket_entry_and_witness_marks", goal_m=MARKS, frame="base",
                deadlines_s=[.5, 1.], payload_kg=.125, control_hz=32, plant_hz=256,
                development_sha256=DEVELOPMENT_SHA, policy="adapted", role="prospective_synthetic_evaluation")


def select_from_development(data):
    groups, candidates = data["observations"], data["candidates"]
    if set(groups) != set(development.FAMILIES) or len(set(data["task_groups"].values())) != 5:
        raise ValueError("Incomplete or overlapping development families")
    choices = {}
    for name, scenario in data["scenarios"].items():
        budgets = scenario["budgets"]
        eligible = []
        for key in candidates:
            statuses = [history.score(rows.get(key), budgets, development.FAMILIES[family])["status"]
                        for family, rows in groups.items()]
            if all(status == "eligible" for status in statuses):
                eligible.append(key)
        chosen = min(eligible, key=lambda k: (candidates[k]["mass_kg"], k.split("/")[-1] != "frozen", k), default=None)
        choices[name] = dict(candidate=chosen, eligible=sorted(eligible), budgets=budgets)
    return choices


def audit():
    pin = source.radial.previous.pinned
    folds = pin(development.ARCHIVE, DEVELOPMENT_SHA)
    choices = select_from_development(folds)
    seal = source.digest([PROTOCOL, choices])
    _, _, matched, trained, face = focus.gasket.sealed_inputs()
    if any(PROTOCOL[k] != face[k] for k in ("payload_kg", "control_hz", "plant_hz")):
        raise ValueError("Changed physical protocol")
    docs = {name: pin(ARCHIVE.with_name(name), sha) for name, sha in face["sources"].items()}
    prior = [pin(development.collar.experiment.ARCHIVE, development.collar.RESULT_SHA),
             pin(focus.ARCHIVE, history.FOCUS_SHA), pin(focus.gasket.ARCHIVE, focus.pooled.gasket.RESULT_SHA)]
    known = [{"goal_m": g} for doc in docs.values() for g in doc.get("goals", []) if axis.edge.coordinates(g)]
    bank = axis.edge.exclusions([*docs.values(), known, matched, trained, face, *prior])
    for goal in MARKS:
        if any(np.allclose(goal, old, rtol=0, atol=1e-12) for old in bank[0]):
            raise ValueError("Task repeats historical goal")
        cube.separation(trained["train_rows"], goal)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40, 80, 3.5))
    if source.transfer.wall.properties(arm)["design_sha256"] != face["design_sha256"]:
        raise ValueError("Different arm")
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant, axial = (docs[m.ARCHIVE.name]["model"] for m in (axis.learned, axis))
    commissioning = docs["embodiment-lateral-commissioned-drive-choice-v1.json"]
    cases = {}
    for part, c in face["cases"].items():
        episode = commissioning["candidate"] if part == rail.edge.panel.choice.AK10 else docs[rail.edge.panel.choice.PARENT]
        start = rail.edge.prior.release_state(episode, commissioning["rows"][part]["phase_trace_sha256"])
        identity = folds["candidates"][part + "/adapted"]
        if (start != c["legs"][0]["start"] or source.digest(start) != identity["start_sha256"]
                or identity["commissioning_traces"] != c["commissioning_traces"]
                or identity["arm_sha256"] != face["design_sha256"] or identity["policy_sha256"] != trained["model_sha256"]
                or identity["inertia_kg_m2"] != c["rotor_inertia_kg_m2"] or identity["mass_kg"] != c["combined_mass_kg"]):
            raise ValueError("Incompatible historical design, policy or commissioning release")

        def step(state, goal):
            tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
            try:
                axis.edge.reject_overlap(goal, tool, bank)
                spacing = cube.separation(trained["train_rows"], goal, np.subtract(goal, tool))
            except ValueError as exc:
                return dict(status="excluded", reason=str(exc), run=None, decision=None, ik=None,
                            request=dict(tool_xyz=tool, goal_xyz=goal))
            decision = axis.learned.adapter.infer(radial, earlier, tool, goal)
            decision = axis.learned.infer(decision, octant, tool, goal)
            extended = axis.learned.infer(decision, axial, tool, goal)
            if extended is not decision and extended["command_m"] is not None:
                extended = dict(extended, branch="axis_augmented_linear")
            decision = cube.extend(extended, trained["model"], tool, goal)
            run = rail.edge.execute(arm, state, goal, decision, measure, identity["inertia_kg_m2"], face["limits"])
            return dict(run, request=dict(tool_xyz=tool, goal_xyz=goal), training_separation=spacing,
                        execution_key=source.digest([part, state, goal, decision["command_m"]]))

        legs = focus.replay.prior.probe.ordered(start, MARKS, step)
        if [l["deadline_s"] for l in legs] != PROTOCOL["deadlines_s"]:
            raise ValueError("Deadline mismatch")
        cases[part] = dict(start_sha256=identity["start_sha256"], commissioning_traces=c["commissioning_traces"],
                           unique_executions=sum(bool(l["outcome"] and l["outcome"]["run"]) for l in legs),
                           mass_kg=identity["mass_kg"], modes={"adapted": dict(legs=legs)}, identity=identity)
    task = dict(goals_m=MARKS, cases=cases, task_sha256=source.digest(MARKS))
    records, count = focus.selection.summarize(task)
    for choice in choices.values():
        candidate = choice["candidate"]
        choice["score"] = history.score(records.get(candidate), choice["budgets"], 2) if candidate else None
    return dict(schema="daedalus.bayonet_socket_transfer.v1", protocol=PROTOCOL, decision_seal_sha256=seal,
                task=task, choices=choices, exclusions_sha256=source.digest(bank), limits=face["limits"],
                prior_family_hashes=folds["task_groups"], unique_executions=count)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
