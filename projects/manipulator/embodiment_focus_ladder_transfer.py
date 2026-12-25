"""Prospectively compare two sealed selection rules on two focus-ladder positions."""
import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_gasket_datum_transfer as gasket
from . import embodiment_multitask_drive_choice as pooled

source, axis, cube, rail, selection, replay = gasket.source, gasket.axis, gasket.cube, gasket.rail, gasket.selection, gasket.replay
PROTOCOL = gasket.ARCHIVE.with_name("embodiment-focus-ladder-protocol-v1.json")
PROTOCOL_SHA = "ddbdff66ad225a489eb83a11e144aaeab273691f2a183b45ffcb4f08d3feca8f"
ARCHIVE = PROTOCOL.with_name("embodiment-focus-ladder-transfer-v1.json")


def sealed_inputs():
    spec = source.radial.previous.pinned(PROTOCOL,PROTOCOL_SHA)
    report = pooled.audit()
    digest = hashlib.sha256(pooled.historical.encoded(report).encode()).hexdigest()
    choices = {k:dict(pooled=v["lightest_robust_choice"],original=v["development_choice"],budgets=v["budgets"])
               for k,v in report["scenarios"].items()}
    if digest!=spec["pooled_report_sha256"] or choices!=spec["scenarios"] or report["development_selection_sha256"]!=spec["selection_sha256"]:
        raise ValueError("Sealed decisions or source mismatch")
    return spec


def audit():
    spec = sealed_inputs()
    _,_,matched,trained,face = gasket.sealed_inputs()
    if (trained["model_sha256"]!=spec["policy_sha256"] or
            any(face[k]!=spec[k] for k in ("payload_kg","control_hz","plant_hz"))):
        raise ValueError("Different simulation protocol or learned model")
    gasket_result = source.radial.previous.pinned(gasket.ARCHIVE,pooled.gasket.RESULT_SHA)
    docs = {n:source.radial.previous.pinned(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    goals = [site["goal_m"] for site in spec["sites"]]
    known = [{"goal_m":g} for doc in docs.values() for g in doc.get("goals",[]) if axis.edge.coordinates(g)]
    bank = axis.edge.exclusions([*docs.values(),known,matched,trained,face,gasket_result])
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
    for name, frozen in spec["scenarios"].items():
        caps = frozen["budgets"]
        budgets = tuple(caps[k] for k in ("mass_kg","requested_torque_nm","stress_pa"))
        scores = {k:selection.screen(row,budgets) for k,row in records.items()}
        scenarios[name] = dict(budgets=caps, all_observed_scores=scores,
            comparison={rule:dict(candidate=frozen[rule], score=scores[frozen[rule]] if frozen[rule] else None)
                        for rule in ("original","pooled")})
    return dict(schema="daedalus.focus_ladder_transfer.v1",protocol_sha256=PROTOCOL_SHA,
                pooled_report_sha256=spec["pooled_report_sha256"],selection_sha256=spec["selection_sha256"],
                policy_sha256=spec["policy_sha256"],design_sha256=face["design_sha256"],
                role=spec["evaluation_role"],previous_task_sha256=pooled.gasket.RESULT_SHA,limits=face["limits"],
                task=task,scenarios=scenarios,unique_executions=count,exclusion_bank_sha256=source.digest(bank))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
