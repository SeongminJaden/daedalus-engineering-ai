"""Re-search one inward wall at fixed task timing using independently commissioned geometry."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_manifold_port_transfer as manifold
from . import embodiment_manifold_schedule_research as schedule
from .embodiment_manifold_port_transfer import (
    BASE_SHA, CHOICE_SHA, COMMON_SHA, DECISION_SHA, FIRST_SHA, HEAVY_SHA, LOAD_SHA,
    PRIOR_TRANSFER_SHA, RESULT_SHA, SADDLE_SHA, SCHEDULE_SHA, SHA, SLOW_SHA, SPEC,
    THIRD_SHA, TRANSFER_SHA, choices, control16, corrected, corrected_route, coverage,
    design, gauge, heavy, loaded_source, old, original_grid, panel, parent, payload_trial,
    plate, prep, previous, previous_panel, recessed, replay, rivet, source, timing, trial,
)

ARCHIVE = manifold.ARCHIVE.with_name("embodiment-manifold-geometry-research-v1.json")
CAPS = dict(stress_pa=95000., requested_nm=4., deadline_s=3.5)
MASS_LIMIT_KG = 1.33

def select(options):
    scores = design.prior.select(options, [200], CAPS)["scores"]
    eligible = [wall for wall, score in scores.items()
                if score["status"] == "feasible" and options[wall]["mass_kg"] <= MASS_LIMIT_KG]
    choice = min(eligible, key=lambda w: (scores[w]["observed_peaks"]["stress_pa"],
                                          options[w]["mass_kg"], w), default=None)
    body = dict(scores=scores, eligible=sorted(eligible), choice=choice, caps=CAPS,
                mass_limit_kg=MASS_LIMIT_KG, options_sha256=source.digest(options),
                objective="Minimum peak stress across commissioning and both marks; then mass and wall ID.")
    return dict(body=body, sha256=source.digest(body))

def audit():
    pin=source.radial.previous.pinned
    common=pin(replay.ARCHIVE,COMMON_SHA)
    stepped=pin(heavy.ARCHIVE,common["donor_sha256"])
    route=pin(loaded_source.ARCHIVE,heavy.LOADED_SHA)
    baseline=pin(control16.ARCHIVE,BASE_SHA)
    commissioning=pin(rivet.ARCHIVE,LOAD_SHA)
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
    prior20=pin(control16.previous_schedule.ARCHIVE,control16.BASE_SHA)
    prior24=pin(control16.reorder.ARCHIVE,control16.previous_schedule.BASE_SHA)
    extra=panel.axis.edge.exclusions([independent,baseline,route,prior20,prior24])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    if source.digest(bank)!=stepped["exclusions_sha256"]:
        raise ValueError("Different governing mark exclusion bank")
    expected=next(iter(thick["cases"].values()))["revised"]["gates"]
    inertia=before["identities"][trial.SPEC["drive"]]["inertia_kg_m2"]
    def decide(tool,goal):
        base=panel.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
        base=panel.axis.learned.infer(base,docs[panel.axis.learned.ARCHIVE.name]["model"],tool,goal)
        axial=panel.axis.learned.infer(base,docs[panel.axis.ARCHIVE.name]["model"],tool,goal)
        if axial is not base and axial["command_m"] is not None:
            axial=dict(axial,branch="axis_augmented_linear")
        frozen=panel.cube.extend(axial,original["model"],tool,goal)
        adapted=panel.cube.extend(frozen,model,tool,goal)
        if adapted is not frozen and adapted["command_m"] is not None:
            adapted=dict(adapted,branch="rotated_cube_fit")
        return adapted

    def execute(arm, state, goal, control, movement, measure):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        proof=original_grid.geometric_request(goal,tool,groups,grid_points,bank)
        row.update(request=dict(tool_xyz=tool,goal_xyz=goal),**proof)
        if proof["reason"] is not None:
            return dict(row,status="excluded")
        action=decide(tool,goal)
        row.update(policy=action,request=dict(tool_xyz=tool,goal_xyz=goal))
        if action["command_m"] is None:
            return dict(row,status="abstained")
        ik=source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            return dict(row,status="ik_failed",ik=ik)
        run=movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,16,inertia,protocol,mass=.2)
        if set(run["checks"])!=set(control)|timing.COMMISSIONING_DIAGNOSTICS:
            raise ValueError("Gate set mismatch")
        gates={k:run["checks"][k] for k in control}
        return dict(row,ik=ik,run=run,gates=gates,status="passed" if all(gates.values()) else "failed")

    nominal=commissioning["cases"]["4.0"]
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm,controller_arm=[source.transfer.wall.section_arm(donor,(40,80,w)) for w in (3.9,4.)]
    actual=source.transfer.wall.properties(arm)["design_sha256"]
    controller=source.transfer.wall.properties(controller_arm)["design_sha256"]
    if (actual!=common["cases"]["3.9"]["plant_sha256"] or controller!=common["controller_design_sha256"]
            or common["limits"]!=protocol["limits"] or common["payload_kg"]!=replay.payload.MASS
            or commissioning["payload_kg"]!=common["payload_kg"] or nominal["design_sha256"]!=controller
            or common["policy_sha256"]!=source.digest(model)):
        raise ValueError("Incompatible load, design, policy or commissioning")



    receipt=pin(corrected.ARCHIVE,corrected_route.RELEASE_SHA)
    transfer=pin(ARCHIVE.with_name("embodiment-stepped-corrected-transfer-v1.json"),TRANSFER_SHA)
    parent_route=pin(corrected_route.ARCHIVE,transfer["route_sha256"])
    if (transfer["actual_design_sha256"]!=actual or transfer["nominal_design_sha256"]!=controller
        or transfer["frozen_policy_sha256"]!=source.digest(model) or transfer["limits"]!=protocol["limits"]
        or receipt["correction_limit_nm"]!=corrected.BIAS_LIMIT_NM or receipt["payload_kg"]!=.15):
        raise ValueError("Changed plant, controller or matched-task inputs")
    extra=panel.axis.edge.exclusions([stepped,parent_route,transfer,common])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    saddle=pin(ARCHIVE.with_name("embodiment-saddle-clip-transfer-v1.json"),SADDLE_SHA)
    extra=panel.axis.edge.exclusions([saddle,[dict(goal_m=[x/1000 for x in mark]) for mark in saddle["task"]["goals_mm"]]])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    releases={"3.9":corrected_route.validated_release(receipt),
              "4.0":loaded_source.release(nominal,receipt["folded_start"])}
    grid_points=[np.asarray(r["delta_mm"])/1000 for r in diagnostic["rows"]]
    first=pin(original_grid.ARCHIVE,FIRST_SHA)
    schedules=pin(ARCHIVE.with_name("embodiment-spacer-paired-schedule-v1.json"),SCHEDULE_SHA)
    inherited_digest=source.digest(bank)
    if (first["exclusions_sha256"]!=inherited_digest or schedules["control_sha256"]!=FIRST_SHA
        or first["model_sha256"]!=source.digest(model) or schedules["fixture_seal"]!=first["pre_inference_seal_sha256"]
        or any(first["outcomes"][w]["release"]!=releases[w] for w in releases)):
        raise ValueError("Prior spacer identity mismatch")
    # Include the actual requests at every tested clock. Roster-only corners have no executions.
    requests=[]
    for w,outcome in first["outcomes"].items():
        for ticks in (12,16,20):
            legs=outcome["legs"] if ticks==16 else schedules["outcomes"][w]["schedules"][str(ticks)]["legs"]
            for leg in legs:
                if leg.get("request"):
                    requests.append(leg["request"])
    prior_goals=[dict(goal_m=[x/1000 for x in mark]) for mark in first["task"]["goals_mm"]]
    extra=panel.axis.edge.exclusions([prior_goals,requests])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]

    heavy_pair=pin(payload_trial.ARCHIVE,HEAVY_SHA)
    previous_choice=pin(design.ARCHIVE,DECISION_SHA)
    setup=protocol["cases"]["short"]
    start=heavy_pair["folded_start"]
    base=previous_choice["options"]["4.0/16"]
    if (heavy_pair["bank_sha256"]!=source.digest(bank) or heavy_pair["policy_sha256"]!=source.digest(model)
        or heavy_pair["test_payload_kg"]!=.2 or heavy_pair["limits"]!=protocol["limits"]
        or base["design_sha256"]!=controller or heavy_pair["rotor_inertia_kg_m2"]!=inertia):
        raise ValueError("Incompatible development controls")
    base_properties=source.transfer.wall.properties(controller_arm)
    controller_arm=source.transfer.wall.section_arm(donor,(40,80,4.1))
    properties=source.transfer.wall.properties(controller_arm)
    measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(controller_arm)
    mass=base["mass_kg"]+(properties["beam"]["mass_kg"]-base_properties["beam"]["mass_kg"])
    candidate_id=properties["design_sha256"]
    if candidate_id==controller or mass<=base["mass_kg"]:
        raise ValueError("Section redesign did not change mass and design")
    state=start
    phases={}
    commissioning_runs={}
    for name,ticks,gates in [("movement",64,design.prior.MOTION),("hold",16,design.prior.HOLD)]:
        run=None
        if state is not None:
            run=payload_trial.movement(controller_arm,controller_arm,measure,state,setup["target_q_rad"],
                                        setup["target_tcp_m"],ticks,inertia,protocol,mass=.2)
            if run["checks"]["completed"] and run["source_reference_sha256"]!=heavy_pair["outcomes"]["4.0"][name]["source_reference_sha256"]:
                raise ValueError("Commissioning reference changed")
        commissioning_runs[name]=run
        phases[name],state=design.prior.phase(run,state,ticks,gates)
    release=state

    def task(goals):
        state=release
        rows=dict(phases)
        legs=[]
        for i,xyz in enumerate(goals):
            goal=[v/1000 for v in xyz]
            leg=execute(controller_arm,state,goal,expected,payload_trial.movement,measure)
            row,state=design.prior.phase(leg["run"],state,16,design.prior.MARK)
            legs.append(leg)
            rows[f"mark_{i+1}"]=dict(row,status=leg["status"])
        return dict(mass_kg=mass,design_sha256=candidate_id,loads={"200":rows}),legs

    candidate,legs=task(heavy_pair["goals_mm"])
    options={"4.0":dict(mass_kg=base["mass_kg"],design_sha256=controller,loads={"200":base["phases"]}),
             "4.1":candidate}
    receipt=select(options)
    selected=receipt["body"]["choice"]
    development_bank=source.digest(bank)
    target=pin(manifold.ARCHIVE,schedule.MANIFOLD_SHA)
    result=dict(choice=selected,goals_mm=target["goals_mm"],score=None,legs=None,
                retrospective=True,baseline_4mm=target["heldout_scores"]["4.0/16"])
    if selected=="4.0":
        result.update(score=result["baseline_4mm"],execution="pinned nominal run")
    elif selected=="4.1":
        if target["policy_sha256"]!=source.digest(model) or target["limits"]!=protocol["limits"]:
            raise ValueError("Evaluation model or limits changed")
        evidence=pin(choices.ARCHIVE,CHOICE_SHA)
        second=pin(ARCHIVE.with_name("embodiment-spacer-disjoint-pair-v1.json"),evidence["evaluation"]["evaluation_sha256"])
        slow=pin(ARCHIVE.with_name("embodiment-spacer-payload-20tick-v1.json"),SLOW_SHA)
        recorded=[leg["request"] for doc in (second,heavy_pair,slow) for case in doc["outcomes"].values()
                  for leg in case["legs"] if leg.get("request")]
        extra=panel.axis.edge.exclusions([recorded,[dict(goal_m=[n/1000 for n in xyz]) for xyz in second["task"]["goals_mm"]]])
        bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
        third=pin(ARCHIVE.with_name("embodiment-spacer-third-pair-v1.json"),THIRD_SHA)
        old_transfer=pin(ARCHIVE.with_name("embodiment-spacer-third-payload-v1.json"),PRIOR_TRANSFER_SHA)
        extra=panel.axis.edge.exclusions([third["outcomes"],old_transfer["outcomes"]])
        bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
        if source.digest(bank)!=target["exclusions_sha256"]:
            raise ValueError("Evaluation bank changed")
        transferred,eval_legs=task(target["goals_mm"])
        result.update(score=select({"4.1":transferred})["body"]["scores"]["4.1"],
                      legs=eval_legs,execution="changed plant from own 200g release")
    return dict(schema="daedalus.manifold_geometry_research.v1", properties=properties,
                control_properties=base_properties, development_options=options,decision=receipt,
                commissioning_runs=commissioning_runs,folded_start=start,release=release,
                development_legs=legs, development_goals_mm=heavy_pair["goals_mm"],evaluation=result,
                payload_kg=.2,policy_sha256=source.digest(model),controller_plant_sha256=candidate_id,
                commissioning_ticks=[64,16],mark_ticks=[16,16],rates_hz=[32,256],
                sources=dict(baseline=HEAVY_SHA,options=DECISION_SHA,manifold=schedule.MANIFOLD_SHA),
                exclusion_banks=dict(development=development_bank,manifold=target["exclusions_sha256"]))

if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
