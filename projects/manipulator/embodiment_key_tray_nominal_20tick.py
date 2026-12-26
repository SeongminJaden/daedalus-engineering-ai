"""Exploratory 20-tick key-tray retiming on the independently commissioned nominal wall."""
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


from . import embodiment_manifold_geometry_research as geometry


from . import embodiment_shim_carrier_transfer as shim
from . import embodiment_shim_equivariant_sequence as policy

from . import embodiment_reed_horizon_choice as horizon

from . import embodiment_key_tray_transfer as keyed
from .embodiment_key_tray_transfer import GEOMETRY_SHA, MODEL_SOURCE_SHA, TASK, CHOICE_FILE, DESIGN_CHOICE_SHA, authored_goals, verify_selection

from . import embodiment_key_tray_nominal as nominal16_source
from . import embodiment_key_tray_20tick as trial20_source

ARCHIVE=nominal16_source.ARCHIVE.with_name("embodiment-key-tray-nominal-20tick-v1.json")
CONTROL_SHA="818ad5214412a8b56362ac9484baac6997d5d3e107a5e62dc1585b4b291651fa"
MATCHED_SHA="ed669e7d9e57b0876a7dea7b7e5c1e0828228ea6229dbbe5626bcbc46d10a40f"
TICKS=trial20_source.TICKS

def audit():
    pin=source.radial.previous.pinned
    prior_choice=pin(ARCHIVE.with_name(CHOICE_FILE),DESIGN_CHOICE_SHA)
    chosen_design=verify_selection(prior_choice)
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
    policy_source=pin(ARCHIVE.with_name("embodiment-shim-equivariant-sequence-v1.json"),MODEL_SOURCE_SHA)
    sealed=policy_source["model"]
    if source.digest(sealed["body"])!=sealed["sha256"] or not sealed["body"]["enabled"]:
        raise ValueError("Frozen policy mismatch")
    def execute(arm, state, goal, control, movement, measure):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        proof=original_grid.geometric_request(goal,tool,groups,grid_points,bank)
        row.update(request=dict(tool_xyz=tool,goal_xyz=goal),**proof)
        if proof["reason"] is not None:
            return dict(row,status="excluded")
        action=policy.infer(sealed,tool,goal)
        row.update(policy=action,request=dict(tool_xyz=tool,goal_xyz=goal))
        if action["command_m"] is None:
            return dict(row,status="abstained")
        ik=source.radial.bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            return dict(row,status="ik_failed",ik=ik)
        run=movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,TICKS,inertia,protocol,mass=.2)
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

    frozen=pin(geometry.ARCHIVE,GEOMETRY_SHA)
    shim.verify_choice(frozen)
    selected=frozen["development_options"]["4.0"]
    commissioning_case=heavy_pair["outcomes"]["4.0"]
    controller_arm=source.transfer.wall.section_arm(donor,(40,80,4.0))
    if (source.transfer.wall.properties(controller_arm)!=frozen["control_properties"]
        or commissioning_case["design_sha256"]!=selected["design_sha256"] or heavy_pair["controller_model_sha256"]!=selected["design_sha256"]
        or source.digest(model)!=frozen["policy_sha256"] or protocol["limits"]!=heavy_pair["limits"]
        or inertia!=heavy_pair["rotor_inertia_kg_m2"] or source.digest(bank)!=heavy_pair["bank_sha256"]):
        raise ValueError("Geometry, policy or donor protocol changed")
    state=heavy_pair["folded_start"]
    phases={}
    for name,ticks,gates in [("movement",64,design.prior.MOTION),("hold",16,design.prior.HOLD)]:
        phases[name],state=design.prior.phase(commissioning_case[name],state,ticks,gates)
        if phases[name]!=selected["loads"]["200"][name]:
            raise ValueError("Commissioning summary mismatch")
    if state is None or state!=commissioning_case["release"]:
        raise ValueError("Missing achieved commissioning release")
    release_sha=source.digest(state)
    target=pin(manifold.ARCHIVE,schedule.MANIFOLD_SHA)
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

    earlier=[target["outcomes"], frozen["development_legs"], frozen["evaluation"]["legs"],
             [dict(goal_m=[v/1000 for v in xyz]) for xyz in target["goals_mm"]]]
    extra=panel.axis.edge.exclusions(earlier)
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]

    shim_control=pin(shim.ARCHIVE,policy.old.DONOR_SHA)
    if source.digest(bank)!=shim_control["receipt"]["body"]["exclusions_sha256"]:
        raise ValueError("Different inherited exclusion bank")
    extra=panel.axis.edge.exclusions([shim_control["legs"]])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    prior_reed={wall:pin(ARCHIVE.with_name(name),sha) for wall,(name,sha) in horizon.PINS.items()}
    horizon.bind(prior_reed)
    if (source.digest(bank)!=prior_reed["4.1"]["receipt"]["body"]["exclusions_sha256"]
        or prior_choice["model_sha256"]!=sealed["sha256"]
        or prior_choice["design_lineage"]["4.0"]["release_sha256"]!=release_sha
        or prior_choice["design_lineage"]["4.0"]["design_sha256"]!=selected["design_sha256"]):
        raise ValueError("Selection release, model or inherited exclusion bank changed")
    extra=panel.axis.edge.exclusions([r["legs"] for r in prior_reed.values()])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    goals=authored_goals()
    distances=[min(float(np.linalg.norm(np.subtract(np.asarray(xyz)/1000,g))) for g in bank[0]) for xyz in goals]
    body=dict(task=trial20_source.TASK,goals_mm=goals,prefix_selection=chosen_design,design_sha256=selected["design_sha256"],
              decision_sha256=frozen["decision"]["sha256"],geometry_study_sha256=GEOMETRY_SHA,
              release_sha256=release_sha,exclusions_sha256=source.digest(bank),policy_sha256=sealed["sha256"],model_source_sha256=MODEL_SOURCE_SHA,
              limits=protocol["limits"], selection_caps=geometry.CAPS, mass_limit_kg=geometry.MASS_LIMIT_KG)
    control=pin(nominal16_source.ARCHIVE,CONTROL_SHA)
    paired=pin(trial20_source.ARCHIVE,MATCHED_SHA)
    paired_body=paired["receipt"]["body"]
    ref=control["receipt"]["body"]
    shared=("goals_mm","policy_sha256","limits","selection_caps","mass_limit_kg","exclusions_sha256")
    if (source.digest(ref)!=control["receipt"]["sha256"] or source.digest(paired_body)!=paired["receipt"]["sha256"]
        or control["release"]!=state or paired["release"]==state or ref["design_sha256"]!=selected["design_sha256"]
        or any(body[k]!=paired_body[k] or body[k]!=ref[k] for k in shared)
        or paired_body["task"]!=body["task"] or paired_body["new_ticks"]!=[TICKS,TICKS] or ref["task"]["ticks"]!=[16,16]):
        raise ValueError("Incompatible control or paired retiming")
    body.update(control_sha256=CONTROL_SHA,matched_20tick_sha256=MATCHED_SHA,commissioning_source_sha256=HEAVY_SHA,
                commissioning_source_pointer="/outcomes/4.0",schedule_role="post-hoc reused fixture",
                old_ticks=[16,16],new_ticks=[TICKS,TICKS],deadline_s=paired_body["deadline_s"])
    receipt=dict(body=body,sha256=source.digest(body))
    measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(controller_arm)
    legs=[]
    for i,xyz in enumerate(goals):
        goal=[v/1000 for v in xyz]
        leg=execute(controller_arm,state,goal,expected,payload_trial.movement,measure)
        if distances[i]<=1e-12 and leg["status"] not in ("blocked","excluded"):
            raise ValueError("Historical target exclusion failed")
        row,state=design.prior.phase(leg["run"],state,TICKS,design.prior.MARK)
        if row["metrics"] and (row["metrics"]["stress_pa"]>geometry.CAPS["stress_pa"] or
                               row["metrics"]["requested_nm"]>geometry.CAPS["requested_nm"]):
            state=None
        legs.append(leg)
        phases[f"mark_{i+1}"]=dict(row,status=leg["status"])
    if legs[0]["policy"]!=control["legs"][0]["policy"] or legs[0]["ik"]!=control["legs"][0]["ik"]:
        raise ValueError("Entry command or IK changed at common release")
    candidate=dict(mass_kg=selected["mass_kg"],phases=phases)
    scores={}
    for count,label in [(1,"primary_first_mark"),(2,"exploratory_full_route")]:
        old_caps=dict(chosen_design["caps"],deadline_s=(80+16*count)/32)
        revised_caps=dict(old_caps,deadline_s=(80+TICKS*count)/32)
        scores[label]=dict(original_schedule=horizon.score(control,count,old_caps),
                           candidate_at_original_budget=horizon.score(candidate,count,old_caps),
                           candidate_at_revised_budget=horizon.score(candidate,count,revised_caps),
                           comparator_4p1mm_at_revised_budget=paired["scores"][label]["candidate_at_revised_budget"])
    return dict(schema="daedalus.key_tray_nominal_20tick.v1",receipt=receipt,release=commissioning_case["release"],
                scores=scores,phases=phases,legs=legs,original_deadline_samples=[
                    trial20_source.deadline_observation(legs[0],16,96),trial20_source.deadline_observation(legs[1],12,112)],
                original_trace_sha256=[l["run"]["trace_sha256"] if l["run"] else None for l in control["legs"]],
                rates_hz=[32,256],commissioning_ticks=[64,16],mass_kg=selected["mass_kg"])

if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
