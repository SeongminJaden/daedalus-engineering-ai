"""Prospective two-family drive transfer using five-family development choices and carried feedback."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_socket_transfer as parent
from . import embodiment_cable_guide_wall_selection as cable

focus,source,axis,cube,rail = parent.focus,parent.source,parent.axis,parent.cube,parent.rail
development,history = parent.development,parent.history
ARCHIVE = parent.ARCHIVE.with_name("embodiment-ordered-drive-panel-v1.json")
FAMILIES = {"gauge_strip":[[.450,.174,.037],[.458,.180,.031]],"clip_seat":[[.454,.171,.029],[.447,.182,.038]]}
PROTOCOL = dict(families=FAMILIES,split="prospective_synthetic_evaluation",deadlines_s=[.5,1.],
                payload_kg=.125,control_hz=32,plant_hz=256,development_sha256=parent.DEVELOPMENT_SHA)


def score(legs, mass_kg, budgets):
    if len(legs)!=2:
        raise ValueError("Incomplete task roster")
    failures=[r["status"] for r in legs if r["status"]!="passed"]
    if failures:
        return dict(status="failed_task",reasons=failures)
    checks=dict(mass=mass_kg<=budgets["mass_kg"],
                stress=all(r["outcome"]["run"]["stress_pa"]<=budgets["stress_pa"] for r in legs),
                torque=all(r["outcome"]["run"]["peak_requested_nm"]<=budgets["requested_torque_nm"] for r in legs))
    return dict(status="passed" if all(checks.values()) else "failed_budget",checks=checks)


def audit():
    pin=source.radial.previous.pinned
    folds=pin(development.ARCHIVE,parent.DEVELOPMENT_SHA)
    choices=parent.select_from_development(folds)
    seal=source.digest([PROTOCOL,choices])
    all_goals=[g for goals in FAMILIES.values() for g in goals]
    if len(set(map(tuple,all_goals)))!=4:
        raise ValueError("Overlapping evaluation targets")
    recent=[pin(parent.ARCHIVE,cable.mark.TASK_SHA),pin(cable.parent.ARCHIVE,cable.SHA),
            pin(cable.ARCHIVE,"1e56a4ac03c7466853be2dc0eaadb5f91a41abeae4fdd6ab22eb1d0886ddf61c")]
    _, _, matched, trained, face = focus.gasket.sealed_inputs()
    if any(PROTOCOL[k] != face[k] for k in ("payload_kg", "control_hz", "plant_hz")):
        raise ValueError("Changed physical protocol")
    docs = {name: pin(ARCHIVE.with_name(name), sha) for name, sha in face["sources"].items()}
    prior = [pin(development.collar.experiment.ARCHIVE, development.collar.RESULT_SHA),
             pin(focus.ARCHIVE, history.FOCUS_SHA), pin(focus.gasket.ARCHIVE, focus.pooled.gasket.RESULT_SHA)]
    known = [{"goal_m": g} for doc in docs.values() for g in doc.get("goals", []) if axis.edge.coordinates(g)]
    bank = axis.edge.exclusions([*docs.values(), known, matched, trained, face, *prior, *recent])
    for goal in all_goals:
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

        families={}
        for family,goals in FAMILIES.items():
            legs=focus.replay.prior.probe.ordered(start,goals,step)
            if [r["deadline_s"] for r in legs]!=PROTOCOL["deadlines_s"]:
                raise ValueError("Changed control deadline")
            families[family]=dict(legs=legs,task_sha256=source.digest([family,goals]),
                                  passed=sum(r["status"]=="passed" for r in legs))
        cases[part]=dict(identity=identity,families=families)
    outcomes={}
    for name,budget in choices.items():
        evaluations={}
        for part,row in cases.items():
            scores={k:score(f["legs"],row["identity"]["mass_kg"],budget["budgets"]) for k,f in row["families"].items()}
            evaluations[part]=dict(tasks=scores,all_passed=all(s["status"]=="passed" for s in scores.values()))
        selected=budget["candidate"]
        if selected is not None and not selected.endswith("/adapted"):
            raise ValueError("No matching selected-policy execution")
        outcomes[name]=dict(selected=selected,evaluations=evaluations,
                            selected_status="abstained" if selected is None else
                                "passed" if evaluations[selected.split("/")[0]]["all_passed"] else "failed")
    return dict(schema="daedalus.ordered_drive_panel.v1",protocol=PROTOCOL,choices=choices,seal_sha256=seal,
                bank_sha256=source.digest(bank),bank_sizes=[len(x) for x in bank],limits=face["limits"],
                training_sha256=trained["model"]["training_sha256"],policy_sha256=trained["model_sha256"],
                cases=cases,outcomes=outcomes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
