"""Prospective three-point stepped fixture under frozen gauge decisions and a 150 g TCP load."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_raised_triangle_loaded as loaded_trial
from . import embodiment_payload_cap_frontier as frontier

control16=loaded_trial.control16
old,trial,gauge,parent=loaded_trial.old,loaded_trial.trial,loaded_trial.gauge,loaded_trial.parent
source,panel,prep=loaded_trial.source,loaded_trial.panel,loaded_trial.prep
coverage,previous,recessed,previous_panel=loaded_trial.coverage,loaded_trial.previous,loaded_trial.recessed,loaded_trial.previous_panel
plate,timing,SHA,SPEC=loaded_trial.plate,loaded_trial.timing,loaded_trial.SHA,loaded_trial.SPEC
RESULT_SHA=loaded_trial.RESULT_SHA
ARCHIVE=old.ARCHIVE.with_name("embodiment-stepped-datum-frontier-transfer-v1.json")
FRONT_SHA="27654b409a7ffb56202c49d0babe6b94e371ec8b65bc0460c4b9a4dd2e1066bb"
LOADED_SHA="cd1dca07e658f87c42601b0fabe9fa6f4b6ab797c23765d4ad0a82bd5e436e51"
TASK=dict(family="stepped_datum_coupon",datums_mm=[[438,173,32],[461,176,36],[449,191,34]],
          ticks=16,payload_kg=.15,handoff="independent from own loaded keyed approach",split="prospective_authored")
movement=loaded_trial.movement


def freeze():
    pin=source.radial.previous.pinned
    front=pin(frontier.ARCHIVE,FRONT_SHA)
    receipt=pin(frontier.receipt.ARCHIVE,frontier.RECEIPT_SHA)["receipt"]
    bindings={}
    for name,r in receipt["entries"].items():
        caps=r["caps"]
        passing=[w for w in front["pareto"] if all(front["scores"][w]["peaks"][k]<=cap for k,cap in caps.items())]
        wall=min(passing,key=lambda w:(front["scores"][w]["peaks"]["mass_kg"],w),default=None)
        if wall!=r["selected"]:
            raise ValueError("Frontier and fixed receipt differ")
        bindings[name]=dict(caps=caps,wall=wall)
    seal=source.digest([FRONT_SHA,frontier.RECEIPT_SHA,LOADED_SHA,TASK,bindings])
    return front,bindings,seal


def evaluate(legs,mass,caps):
    reasons=[]
    missing=[]
    if mass>caps["mass_kg"]:
        reasons.append("mass_kg")
    for i,row in enumerate(legs):
        if row["status"]!="passed":
            reasons.append([i,row["status"]])
        run=row["run"]
        if run is None:
            missing.append(i)
            continue
        metrics=dict(requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],tracking_m=run["trace"][-1]["error_m"])
        reasons.extend([i,k] for k,v in metrics.items() if v>caps[k])
    if len(legs)!=3:
        missing.extend(range(len(legs),3))
    return dict(status="failed" if reasons else "unassessed" if missing else "passed",violations=reasons,
                unobserved_physics=missing)


def audit():
    pin=source.radial.previous.pinned
    front,bindings,seal=freeze()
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
        prior_case=loaded_report["routes"][w]
        state=prior_case["approach"][0]["start"]
        if source.digest(state)!=prior_case["commissioning_release_sha256"]:
            raise ValueError("Invalid loaded commissioning release")
        for leg in prior_case["approach"]:
            state=control16.terminal(leg,state,24)
        if state!=prior_case["own_task_start"] or loaded_report["model_sha256"]!=source.digest(model):
            raise ValueError("Changed achieved approach or frozen model")
        arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,wall))
        design=source.transfer.wall.properties(arm)["design_sha256"]
        if (design!=prior_case["design_sha256"] or design!=front["scores"][w]["witness_ids"]["mass_kg"]
                or loaded_report["payload_kg"]!=TASK["payload_kg"] or protocol["limits"]!=loaded_report["limits"]):
            raise ValueError("Incompatible loaded assembly")
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        legs=[execute(state,[x/1000 for x in xyz],expected,True) for xyz in TASK["datums_mm"]]
        cases[w]=dict(marks=legs,design_sha256=design,start_sha256=source.digest(state),
                      mass_kg=front["scores"][w]["peaks"]["mass_kg"])
    contexts={}
    for name,binding in bindings.items():
        fixed={w:evaluate(c["marks"],c["mass_kg"],binding["caps"]) for w,c in cases.items()}
        w=binding["wall"]
        contexts[name]=dict(fixed=fixed,frozen_wall=w,frozen_status=fixed[w]["status"] if w else "selector_abstained")
    return dict(schema="daedalus.stepped_datum_frontier_transfer.v1",task=TASK,pre_inference_seal_sha256=seal,
                frontier_sha256=FRONT_SHA,source_receipt_sha256=frontier.RECEIPT_SHA,loaded_start_source_sha256=LOADED_SHA,
                bindings=bindings,model_sha256=source.digest(model),training_hashes=prior["training_hashes"],
                exclusions_sha256=source.digest(bank),limits=protocol["limits"],cases=cases,contexts=contexts,
                target_125g_evidence=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
