"""Fixed 20-tick comparison from authenticated 200 g commissioning releases."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_thin_plant as replay
from . import embodiment_stepped_gravity_correction as corrected
from . import embodiment_stepped_corrected_route as corrected_route

from . import embodiment_spacer_grid_protocol as original_grid
from . import embodiment_spacer_disjoint_payload as prior_payload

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
ARCHIVE=heavy.ARCHIVE.with_name("embodiment-spacer-payload-20tick-v1.json")


TRANSFER_SHA="094443b6eaf9d2ce0dcc50c814d99910d5fbd7b1a3587e897900657470051947"
SADDLE_SHA="e50c3fdf3219a71bfa0cfb276f669b687f61ea25222cd21773a580734466779d"
FIRST_SHA="7d6a7e0a4e5757010933ba362096080a6ba55605010da7c3a7f4c30b36a17162"
SCHEDULE_SHA="b12efb69d05538431f9a90b2047e1097730734735491248c7940d74eba88700c"


BASELINE_SHA="f10b4ae93abb1d8c4afc3d5576ff5818d722b300437af719ce7f41f705c3a8b1"
TEST_MASS=.2
loaded,payload=corrected.loaded,corrected.payload


LOADED_CONTROL_SHA="6c345fbf22f9d7a18f07453ebf28694a9914f6f0ea2e5b8e94275a6c560c3d92"


def metrics(case,legs,ticks):
    phases=[("movement",case["movement"]),("hold",case["hold"])]
    phases.extend((f"mark_{i+1}",leg["run"]) for i,leg in enumerate(legs))
    measured=[(name,run) for name,run in phases if run is not None]
    peak=max(measured,key=lambda item:item[1]["stress_pa"])
    completed=case["release"] is not None and len(legs)==2 and all(l["status"]=="passed" for l in legs)
    return dict(statuses=[leg["status"] for leg in legs],completed=completed,
                episode_planned_s=(80+2*ticks)/32,episode_observed_s=sum(r["trace"][-1]["time_s"] for _,r in measured),
                elapsed_from_release_s=sum(l["run"]["trace"][-1]["time_s"] for l in legs if l["run"]),
                peak_stress_pa=peak[1]["stress_pa"],stress_witness=peak[0],
                stress_headroom_pa=95000.-peak[1]["stress_pa"],
                passes_stress_reserve=completed and peak[1]["stress_pa"]<=95000.,
                requested_nm=max(r["peak_requested_nm"] for _,r in measured),
                task_requested_nm=max((l["run"]["peak_requested_nm"] for l in legs if l["run"]),default=None),
                min_gap_mm=min(r["min_gap_mm"] for _,r in measured),
                clips=sum(r["clipped_commands"] for _,r in measured),
                mark_errors_mm=[l["run"]["trace"][-1]["error_m"]*1000 if l["run"] else None for l in legs],
                failure_gates=[sorted(g for g,b in (l["gates"] or {}).items() if not b) for l in legs],
                traces=[r["trace_sha256"] for _,r in measured])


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
        run=movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,20,inertia,protocol,mass=TEST_MASS)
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

    baseline=pin(ARCHIVE.with_name("embodiment-spacer-disjoint-pair-v1.json"),BASELINE_SHA)
    if (baseline["exclusions_sha256"]!=source.digest(bank) or baseline["model_sha256"]!=source.digest(model)
        or baseline["limits"]!=protocol["limits"] or baseline["payload_kg"]!=.15 or baseline["task"]["ticks_per_mark"]!=16
        or baseline["selection_status"]!="selected" or set(baseline["task_gates"])!=set(expected)):
        raise ValueError("Unmatched disjoint-pair control")
    goals=baseline["task"]["goals_mm"]

    loaded_control=pin(prior_payload.ARCHIVE,LOADED_CONTROL_SHA)
    if (loaded_control["test_payload_kg"]!=TEST_MASS or loaded_control["baseline_sha256"]!=BASELINE_SHA
        or loaded_control["goals_mm"]!=goals or loaded_control["fixture_seal"]!=baseline["pre_inference_seal_sha256"]
        or loaded_control["limits"]!=protocol["limits"] or loaded_control["bank_sha256"]!=source.digest(bank)
        or loaded_control["policy_sha256"]!=source.digest(model) or loaded_control["controller_model_sha256"]!=controller
        or loaded_control["rotor_inertia_kg_m2"]!=inertia):
        raise ValueError("Loaded control identity mismatch")
    outcomes={}
    for wall,plant in [("3.9",arm),("4.0",controller_arm)]:
        case=loaded_control["outcomes"][wall]
        design=source.transfer.wall.properties(plant)["design_sha256"]
        if design!=case["design_sha256"]:
            raise ValueError("Wrong commissioned geometry")
        state=loaded_control["folded_start"]
        for key in ("movement","hold"):
            run=case[key]
            gates=rivet.commission.commission.MOTION_GATES if key=="movement" else run["checks"]
            state=corrected.prior.advance(run,state,gates)
        if state!=case["release"]:
            raise ValueError("Invalid 200 g release")
        control_state=state
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
        legs=[]
        for xyz,old_leg in zip(goals,case["legs"],strict=True):
            goal=[v/1000 for v in xyz]
            if goal!=old_leg["goal_m"]:
                raise ValueError("Different 16-tick goal")
            control_state=control16.terminal(old_leg,control_state,16)
            leg=execute(plant,state,goal,expected,prior_payload.movement,measure)
            if not legs and (leg["policy"]!=old_leg["policy"] or leg["ik"]!=old_leg["ik"]):
                raise ValueError("First request, decision or IK differs from 16-tick control")
            state=control16.terminal(leg,state,20)
            legs.append(leg)
        outcomes[wall]=dict(design_sha256=design,release_sha256=source.digest(case["release"]),
                            legs=legs,control16=metrics(case,case["legs"],16),trial20=metrics(case,legs,20))
    return dict(schema="daedalus.spacer_payload_20tick.v1",source_sha256=LOADED_CONTROL_SHA,fixture_seal=loaded_control["fixture_seal"],
                goals_mm=goals,payload_kg=TEST_MASS,policy_sha256=source.digest(model),bank_sha256=source.digest(bank),
                limits=protocol["limits"],stress_reserve_pa=95000.,controller_hz=32,plant_hz=256,outcomes=outcomes)
if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
