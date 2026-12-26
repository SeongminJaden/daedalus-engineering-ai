"""Complete 125 g stepped-datum coverage without changing the six sealed design bindings."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_datum_frontier_transfer as heavy

old,trial,gauge,parent=heavy.old,heavy.trial,heavy.gauge,heavy.parent
source,panel,prep=heavy.source,heavy.panel,heavy.prep
coverage,previous,recessed,previous_panel=heavy.coverage,heavy.previous,heavy.recessed,heavy.previous_panel
plate,timing,SHA,SPEC=heavy.plate,heavy.timing,heavy.SHA,heavy.SPEC
control16,loaded_trial=heavy.control16,heavy.loaded_trial
RESULT_SHA,LOADED_SHA=heavy.RESULT_SHA,heavy.LOADED_SHA
STEPPED_SHA="d5f565cec7c1ee8737d93434c70ae9d57517b43dbd7bfaaa046747d2ade5f7f7"
ARCHIVE=heavy.ARCHIVE.with_name("embodiment-stepped-datum-two-load-v1.json")
TASK=dict(heavy.TASK,payload_kg=.125,split="reused stepped-fixture follow-up")
movement=prep.movement


def combined(a,b):
    statuses={a["status"],b["status"]}
    return "failed" if "failed" in statuses else "unassessed" if "unassessed" in statuses else "passed"


def audit():
    pin=source.radial.previous.pinned
    front,bindings,seal=heavy.freeze()
    paired=pin(heavy.ARCHIVE,STEPPED_SHA)
    if (bindings!=paired["bindings"] or seal!=paired["pre_inference_seal_sha256"] or paired["task"]!=heavy.TASK
            or prep.loaded.MASS!=TASK["payload_kg"] or paired["task"]["ticks"]!=16):
        raise ValueError("Changed task, decision or payload")
    loaded_report=pin(loaded_trial.ARCHIVE,LOADED_SHA)
    baseline=pin(control16.ARCHIVE,loaded_trial.BASE_SHA)
    independent=pin(old.ARCHIVE,RESULT_SHA)
    donor=pin(trial.ARCHIVE,gauge.SHA)
    thick=pin(parent.ARCHIVE,SHA)
    prior=pin(recessed.ARCHIVE,previous_panel.SHA)
    past=pin(previous_panel.ARCHIVE,plate.SHA)
    diagnostic=pin(coverage.ARCHIVE,recessed.SHA)
    adaptation=pin(coverage.study.ARCHIVE,coverage.ADAPTER_SHA)
    original=pin(panel.cube.ARCHIVE,panel.focus.gasket.replay.SHA)
    model=adaptation["model"]
    if (diagnostic["counts"]["added"]!=8 or diagnostic["source_sha256"]!=coverage.ADAPTER_SHA
            or source.digest(model)!=diagnostic["model_sha256"] or model["parent_sha256"]!=original["model_sha256"]
            or source.digest(adaptation["training"])!=model["training_sha256"]):
        raise ValueError("Incompatible frozen models or support diagnostic")
    selection=pin(timing.ARCHIVE,trial.SHA)
    plate_record=pin(plate.ARCHIVE,timing.SHA)
    chosen=selection["development_ticks"]
    if chosen!={"adapted":24,"frozen":None} or selection["model_sha256"]!=source.digest(model):
        raise ValueError("Changed development decision or policy")

    before=pin(previous.ARCHIVE,coverage.study.SHA)
    dev=pin(panel.ARCHIVE,previous.SHA)
    _,_,matched,trained,face=panel.focus.gasket.sealed_inputs()
    if original["model_sha256"]!=dev["policy_sha256"] or original["model_sha256"]!=trained["model_sha256"]:
        raise ValueError("Different parent policy")
    docs={n:pin(ARCHIVE.with_name(n),sha) for n,sha in face["sources"].items()}
    known=[{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if panel.axis.edge.coordinates(g)]
    history=[pin(panel.development.collar.experiment.ARCHIVE,panel.development.collar.RESULT_SHA),
             pin(panel.focus.ARCHIVE,panel.history.FOCUS_SHA),pin(panel.focus.gasket.ARCHIVE,panel.focus.pooled.gasket.RESULT_SHA),
             pin(panel.parent.ARCHIVE,panel.cable.mark.TASK_SHA),pin(panel.cable.parent.ARCHIVE,panel.cable.SHA),
             pin(panel.cable.ARCHIVE,"1e56a4ac03c7466853be2dc0eaadb5f91a41abeae4fdd6ab22eb1d0886ddf61c")]
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev,before,adaptation,diagnostic,prior,past,plate_record,selection])
    lateral=docs["embodiment-radial-lateral-adaptation-v1.json"]
    name="embodiment-behavior-clone-train-v1.json"
    train=pin(ARCHIVE.with_name(name),lateral["sources"][name])
    groups=dict(terrace_dogleg=[s for e in train["episodes"] for s in e["samples"]],
                lateral=lateral["training"]["rows"],octant=docs[panel.axis.learned.ARCHIVE.name]["training_records"],
                axial=docs[panel.axis.ARCHIVE.name]["derived_training_records"],cube=adaptation["training"])
    if prior["model_sha256"]!=source.digest(model) or prior["training_hashes"]!={k:source.digest(v) for k,v in groups.items()}:
        raise ValueError("Frozen fallback or training groups changed")
    if source.digest(bank)!=donor["exclusion_sha256"] or thick["policy_sha256"]!=source.digest(model):
        raise ValueError("Task bank or sealed policy mismatch")
    extra=panel.axis.edge.exclusions([donor,thick,pin(gauge.ARCHIVE,parent.SHA)])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    if independent["seal_sha256"]!=source.digest([SPEC,SHA,gauge.SHA,model,bank]) or independent["model_sha256"]!=source.digest(model):
        raise ValueError("Independent experiment seal mismatch")
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    if protocol["limits"]!=thick["limits"] or thick["limits"]!=donor["limits"]:
        raise ValueError("Limits changed")
    predecessor20=pin(control16.previous_schedule.ARCHIVE,control16.BASE_SHA)
    predecessor24=pin(control16.reorder.ARCHIVE,control16.previous_schedule.BASE_SHA)
    historical=panel.axis.edge.exclusions([independent,baseline,loaded_report,predecessor20,predecessor24])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,historical)]
    expected=next(iter(thick["cases"].values()))["revised"]["gates"]
    inertia=before["identities"][trial.SPEC["drive"]]["inertia_kg_m2"]
    def decide(tool,goal,rotate):
        base=panel.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
        base=panel.axis.learned.infer(base,docs[panel.axis.learned.ARCHIVE.name]["model"],tool,goal)
        axial=panel.axis.learned.infer(base,docs[panel.axis.ARCHIVE.name]["model"],tool,goal)
        if axial is not base and axial["command_m"] is not None:
            axial=dict(axial,branch="axis_augmented_linear")
        frozen=panel.cube.extend(axial,original["model"],tool,goal)
        if not rotate:
            return frozen
        adapted=panel.cube.extend(frozen,model,tool,goal)
        if adapted is not frozen and adapted["command_m"] is not None:
            adapted=dict(adapted,branch="rotated_cube_fit")
        return adapted

    keyedbank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev])
    if source.digest(keyedbank)!=before["evaluation_bank_sha256"]:
        raise ValueError("Approach bank mismatch")
    def execute(state,goal,control,rotate):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        delta=np.subtract(goal,tool)
        try:
            panel.axis.edge.reject_overlap(goal,tool,bank if rotate else keyedbank)
            if rotate:
                distances={k:recessed.distances(v,goal,delta) for k,v in groups.items()}
                nearest=min(np.linalg.norm(delta-np.asarray(r["delta_mm"])/1000) for r in diagnostic["rows"])
                row.update(training_separation=distances,nearest_grid_m=float(nearest))
                if nearest<=1e-12 or min(min(d.values()) for d in distances.values())<trial.SPEC["training_minimum_m"]:
                    raise ValueError("Training or grid exclusion")
            else:
                row["training_separation"]=panel.cube.separation(trained["train_rows"],goal,delta)
        except ValueError as exc:
            return dict(row,status="excluded",reason=str(exc))
        action=decide(tool,goal,rotate)
        row.update(policy=action,request=dict(tool_xyz=tool,goal_xyz=goal))
        if action["command_m"] is None:
            return dict(row,status="abstained")
        ik=source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            return dict(row,status="ik_failed",ik=ik)
        run=movement(arm,measure,state,ik["retarget_q_rad"],goal,16 if rotate else 24,inertia,protocol)
        if set(run["checks"])!=set(control)|timing.COMMISSIONING_DIAGNOSTICS:
            raise ValueError("Gate set mismatch")
        gates={k:run["checks"][k] for k in control}
        return dict(row,ik=ik,run=run,gates=gates,status="passed" if all(gates.values()) else "failed")

    cases={}
    for wall in SPEC["wall_mm"]:
        w=str(wall)
        prior_case=paired["cases"][w]
        state=old.approach_end(before if wall==3.5 else thick,wall==3.5)
        if (source.digest(state)!=baseline["routes"][w]["start_sha256"] or source.digest(state)==prior_case["start_sha256"]
                or source.digest(model)!=paired["model_sha256"] or source.digest(bank)!=paired["exclusions_sha256"]):
            raise ValueError("Different policy, exclusions or incorrect payload release")
        arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,wall))
        design=source.transfer.wall.properties(arm)["design_sha256"]
        if (design!=prior_case["design_sha256"] or design!=front["scores"][w]["witness_ids"]["mass_kg"]
                or loaded_report["control_payload_kg"]!=TASK["payload_kg"] or protocol["limits"]!=loaded_report["limits"]):
            raise ValueError("Incompatible loaded assembly")
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs=[execute(state,[x/1000 for x in xyz],expected,True) for xyz in TASK["datums_mm"]]
        cases[w]=dict(marks=legs,design_sha256=design,start_sha256=source.digest(state),
                      mass_kg=front["scores"][w]["peaks"]["mass_kg"])
    contexts={}
    for name,binding in bindings.items():
        fixed={}
        for w,c in cases.items():
            low=heavy.evaluate(c["marks"],c["mass_kg"],binding["caps"])
            high=paired["contexts"][name]["fixed"][w]
            fixed[w]=dict(at_125g=low,at_150g=high,both=combined(low,high))
        w=binding["wall"]
        contexts[name]=dict(fixed=fixed,frozen_wall=w,frozen_status=fixed[w]["both"] if w else "selector_abstained")
    return dict(schema="daedalus.stepped_datum_two_load.v1",task=TASK,original_seal_sha256=seal,
                source_150g_sha256=STEPPED_SHA,source_125g_route_sha256=loaded_trial.BASE_SHA,
                bindings=bindings,model_sha256=source.digest(model),exclusions_sha256=source.digest(bank),
                limits=protocol["limits"],cases=cases,contexts=contexts)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
