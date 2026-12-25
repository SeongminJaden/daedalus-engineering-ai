"""Evaluate sealed faceplate choices on a preregistered three-site position task."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cube_drive_selection as selection

replay = selection.replay
source, axis, cube, rail = replay.source, replay.axis, replay.cube, replay.rail
PROTOCOL = selection.ARCHIVE.with_name("embodiment-gasket-datum-protocol-v1.json")
PROTOCOL_SHA = "1217f3a87f1fa3c782b8f59fe476153e039fb068e10c84d0e3602f8c39bac953"
ARCHIVE = PROTOCOL.with_name("embodiment-gasket-datum-transfer-v1.json")


def sealed_inputs():
    pin = source.radial.previous.pinned
    spec = pin(PROTOCOL,PROTOCOL_SHA)
    choices = pin(selection.ARCHIVE,spec["choice_source_sha256"])
    if source.digest(choices["choices"])!=spec["development_choice_sha256"]:
        raise ValueError("Different development selection")
    matched = pin(replay.ARCHIVE,choices["source_sha256"])
    trained = pin(cube.ARCHIVE,matched["source_sha256"])
    face = pin(replay.prior.ARCHIVE,trained["faceplate_source_sha256"])
    if (spec["policy_sha256"]!=source.digest(trained["model"]) or spec["payload_kg"]!=face["payload_kg"]
            or spec["control_hz"]!=face["control_hz"] or spec["plant_hz"]!=face["plant_hz"]
            or sorted(face["cases"])!=spec["drive_candidates"]):
        raise ValueError("Protocol compatibility failure")
    return spec,choices,matched,trained,face


def audit():
    spec,choices,matched,trained,face = sealed_inputs()
    docs = {n:source.radial.previous.pinned(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    goals = [site["goal_m"] for site in spec["sites"]]
    known = [{"goal_m":g} for doc in docs.values() for g in doc.get("goals",[]) if axis.edge.coordinates(g)]
    bank = axis.edge.exclusions([*docs.values(),known,matched,trained,face])
    for goal in goals:
        if any(np.allclose(goal,g,rtol=0,atol=1e-12) for g in bank[0]):
            raise ValueError("Repeated protocol goal")
        cube.separation(trained["train_rows"],goal)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"]!=face["design_sha256"]:
        raise ValueError("Changed arm")
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant, axis_model = (docs[module.ARCHIVE.name]["model"] for module in (axis.learned,axis))
    cases = {}
    for part,c in face["cases"].items():
        start = c["legs"][0]["start"]
        if source.digest(start)!=c["start_sha256"] or trained["cases"][part]["start_sha256"]!=c["start_sha256"]:
            raise ValueError("Release identity mismatch")
        def step(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            axis.edge.reject_overlap(goal,tool,bank)
            spacing = cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
            original = axis.learned.adapter.infer(radial,earlier,tool,goal)
            octant_result = axis.learned.infer(original,octant,tool,goal)
            original = axis.learned.infer(octant_result,axis_model,tool,goal)
            if original is not octant_result and original["command_m"] is not None:
                original = dict(original,branch="axis_augmented_linear")
            decision = cube.extend(original,trained["model"],tool,goal)
            key = source.digest([part,state,goal,decision["command_m"]])
            outcome = rail.edge.execute(arm,state,goal,decision,measure,c["rotor_inertia_kg_m2"],face["limits"])
            return dict(outcome,request=dict(tool_xyz=tool,goal_xyz=goal),baseline_decision=original,
                        execution_key=key,training_separation=spacing)
        legs = replay.prior.probe.ordered(start,goals,step)
        if [leg["deadline_s"] for leg in legs]!=[s["deadline_s"] for s in spec["sites"]]:
            raise ValueError("Different site deadlines")
        cases[part] = dict(start_sha256=c["start_sha256"],commissioning_traces=c["commissioning_traces"],
                           mass_kg=c["combined_mass_kg"],rotor_inertia_kg_m2=c["rotor_inertia_kg_m2"],
                           modes={"adapted":dict(legs=legs)},unique_executions=sum(
                               bool(l["outcome"] and l["outcome"]["run"]) for l in legs))
    task = dict(goals_m=goals,cases=cases,task_sha256=source.digest(goals))
    records, count = selection.summarize(task)
    scenarios = {}
    for name,chosen in choices["choices"].items():
        key = chosen["choice"]
        caps = choices["limits"][name]
        budgets = tuple(caps[k] for k in ("mass_kg","requested_torque_nm","stress_pa"))
        scores = {k:selection.screen(row,budgets) for k,row in records.items()}
        scenarios[name] = dict(sealed_candidate=key,budgets=caps,selected_score=scores[key] if key else None,
                               all_observed_scores=scores)
    return dict(schema="daedalus.gasket_datum_transfer.v1",protocol_sha256=PROTOCOL_SHA,
                selection_source_sha256=spec["choice_source_sha256"],policy_sha256=spec["policy_sha256"],
                selection_sha256=spec["development_choice_sha256"],design_sha256=face["design_sha256"],
                task=task,scenarios=scenarios,unique_executions=count,bank_sha256=source.digest(bank),
                role=spec["evaluation_role"],limits=face["limits"])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
