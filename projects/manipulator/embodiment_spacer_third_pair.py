"""Validate the two-pair budget choice on the next new pair of spacer corners."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_thin_plant as replay
from . import embodiment_stepped_gravity_correction as corrected
from . import embodiment_stepped_corrected_route as corrected_route

from . import embodiment_spacer_grid_protocol as original_grid

from . import embodiment_spacer_pair_choice_transfer as choices

heavy=replay.paired.heavy
loaded_source=heavy.loaded_trial
control16=heavy.control16
old,trial,gauge,parent=heavy.old,heavy.trial,heavy.gauge,heavy.parent
source,panel,prep=heavy.source,heavy.panel,heavy.prep
coverage,previous,recessed,previous_panel=heavy.coverage,heavy.previous,heavy.recessed,heavy.previous_panel
plate,timing,SHA,SPEC=heavy.plate,heavy.timing,heavy.SHA,heavy.SPEC
RESULT_SHA,BASE_SHA=heavy.RESULT_SHA,loaded_source.BASE_SHA
rivet,LOAD_SHA=loaded_source.rivet,loaded_source.LOAD_SHA
COMMON_SHA="e2fe5a427e0bf0b432144f982b9f441c4552f1229b1d0172c6722c93007de935"
ARCHIVE=heavy.ARCHIVE.with_name("embodiment-spacer-third-pair-v1.json")


TRANSFER_SHA="094443b6eaf9d2ce0dcc50c814d99910d5fbd7b1a3587e897900657470051947"
SADDLE_SHA="e50c3fdf3219a71bfa0cfb276f669b687f61ea25222cd21773a580734466779d"
FIRST_SHA="7d6a7e0a4e5757010933ba362096080a6ba55605010da7c3a7f4c30b36a17162"
SCHEDULE_SHA="b12efb69d05538431f9a90b2047e1097730734735491248c7940d74eba88700c"


CHOICE_SHA="66a0831329cb70ee0f0c3270aec206747fe851e198d63975ca0766b66ee43724"
HEAVY_SHA="6c345fbf22f9d7a18f07453ebf28694a9914f6f0ea2e5b8e94275a6c560c3d92"
SLOW_SHA="d32b2be3c5cffdd2276234459fdb393f2a5ac0adbe5c82a4ad591bd15507fbf5"


def freeze(report):
    if source.digest(report["development"]["body"])!=report["development"]["sha256"]:
        raise ValueError("Changed first-pair seal")
    designs={}
    required=[f"{group}/{leg}" for group in ("first","second") for leg in choices.REQUIRED]
    for wall,first_design in report["development"]["body"]["designs"].items():
        second=report["evaluation"]["designs"][wall]
        if any(first_design[k]!=second[k] for k in ("mass_kg","geometry_sha256","release_sha256")):
            raise ValueError("Unpaired development identity")
        rows={f"{group}/{k}":v for group,c in [("first",first_design),("second",second)] for k,v in c["rows"].items()}
        designs[wall]=dict(mass_kg=second["mass_kg"],rows=rows)
    caps=choices.CAPS["stress_reserve"]
    decision=choices.paired.choose(designs,caps,required)
    return dict(decision=decision,sha256=source.digest([CHOICE_SHA,decision]),source_sha256=CHOICE_SHA)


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
        run=movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,16,inertia,protocol)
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
    release_tools={w:forward_kinematics(a,releases[w]["q_rad"]).tool_position().tolist()
                   for w,a in [("3.9",arm),("4.0",controller_arm)] if releases[w] is not None}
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
    evidence=pin(choices.ARCHIVE,CHOICE_SHA)
    frozen=freeze(evidence)
    second=pin(ARCHIVE.with_name("embodiment-spacer-disjoint-pair-v1.json"),evidence["evaluation"]["evaluation_sha256"])
    heavy_pair=pin(ARCHIVE.with_name("embodiment-spacer-disjoint-payload-v1.json"),HEAVY_SHA)
    slow_pair=pin(ARCHIVE.with_name("embodiment-spacer-payload-20tick-v1.json"),SLOW_SHA)
    if (source.digest(bank)!=second["exclusions_sha256"] or heavy_pair["baseline_sha256"]!=evidence["evaluation"]["evaluation_sha256"]
        or slow_pair["source_sha256"]!=HEAVY_SHA or second["model_sha256"]!=source.digest(model)
        or any(d["goals_mm"]!=second["task"]["goals_mm"] for d in [heavy_pair,slow_pair])):
        raise ValueError("Second-pair history mismatch")
    recorded=[leg["request"] for doc in (second,heavy_pair,slow_pair) for case in doc["outcomes"].values()
              for leg in case["legs"] if leg.get("request")]
    extra=panel.axis.edge.exclusions([recorded,[dict(goal_m=[n/1000 for n in xyz]) for xyz in second["task"]["goals_mm"]]])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extra)]
    selected,roster=original_grid.select_pair(release_tools,lambda goal,tool:original_grid.geometric_request(goal,tool,groups,grid_points,bank))
    if selected and any(mark in first["task"]["goals_mm"]+second["task"]["goals_mm"] for mark in selected):
        raise ValueError("Repeated a prior spacer goal")

    task=dict(original_grid.GRID,goals_mm=selected,split="prospective_disjoint_pair_within_fixture")
    seal=source.digest([frozen,HEAVY_SHA,SLOW_SHA,task,roster,FIRST_SHA,SCHEDULE_SHA,SADDLE_SHA,TRANSFER_SHA,corrected_route.RELEASE_SHA,LOAD_SHA,actual,controller,
                        source.digest(model),source.digest(bank),releases,protocol["limits"],sorted(expected)])
    outcomes={}
    for wall,plant,movement in [("3.9",arm,corrected.movement),("4.0",controller_arm,replay.movement)]:
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
        state=releases[wall]
        legs=[]
        for xyz in selected or []:
            goal=[v/1000 for v in xyz]
            leg=execute(plant,state,goal,expected,movement,measure)
            state=control16.terminal(leg,state,16)
            legs.append(leg)
        outcomes[wall]=dict(design_sha256=source.transfer.wall.properties(plant)["design_sha256"],
                            release=releases[wall],legs=legs,completed=selected is not None and state is not None)
    scored={}
    for w,case in outcomes.items():
        rows={}
        state=case["release"]
        for key,leg in zip(choices.REQUIRED,case["legs"]):
            rows[key],state=choices.paired.observe(leg,state,16,choices.GATES)
        scored[w]=dict(rows=rows,mass_kg=evidence["evaluation"]["designs"][w]["mass_kg"])
    oracle=choices.paired.choose(scored,frozen["decision"]["caps"],choices.REQUIRED)
    fixed=frozen["decision"]["choice"]
    return dict(schema="daedalus.spacer_third_pair.v1",frozen_choice=frozen,post_execution_oracle=oracle,
                selected_option_status=oracle["scores"][fixed]["status"] if fixed else "abstained",
                second_pair_sha256=evidence["evaluation"]["evaluation_sha256"],heavy_pair_sha256=HEAVY_SHA,slow_pair_sha256=SLOW_SHA,
                prior_pair_sha256=FIRST_SHA,prior_schedules_sha256=SCHEDULE_SHA,
                inherited_bank_sha256=inherited_digest,additional_exclusion_goals_m=extra[0],
                additional_exclusion_displacements_m=extra[1],task=task,roster=roster,
                prior_excluded_fixture_sha256=SADDLE_SHA,selection_status="selected" if selected else "abstained",pre_inference_seal_sha256=seal,
                previous_fixture_sha256=TRANSFER_SHA,corrected_release_sha256=corrected_route.RELEASE_SHA,
                nominal_commission_sha256=LOAD_SHA, model_sha256=source.digest(model), exclusions_sha256=source.digest(bank),
                training_hashes={k:source.digest(v) for k,v in groups.items()},
                minimum_training_separation_m=trial.SPEC["training_minimum_m"], controller_model_sha256=controller,
                correction_limit_nm=corrected.BIAS_LIMIT_NM, payload_kg=replay.payload.MASS,
                controller_hz=32,plant_hz=256,task_gates=sorted(expected),limits=protocol["limits"],outcomes=outcomes)
if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
