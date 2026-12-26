"""Paired 12/16/20-tick feedback schedules for the archived ordered spacer route."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_thin_plant as replay
from . import embodiment_spacer_grid_protocol as spacer

corrected, corrected_route, heavy = spacer.corrected, spacer.corrected_route, spacer.heavy
source,panel,prep=spacer.source,spacer.panel,spacer.prep
loaded_source,control16=spacer.loaded_source,spacer.control16
old,trial,gauge,parent=spacer.old,spacer.trial,spacer.gauge,spacer.parent
coverage,previous,recessed,previous_panel=spacer.coverage,spacer.previous,spacer.recessed,spacer.previous_panel
plate,timing,SHA,SPEC=spacer.plate,spacer.timing,spacer.SHA,spacer.SPEC
RESULT_SHA,BASE_SHA=spacer.RESULT_SHA,spacer.BASE_SHA
rivet,LOAD_SHA=spacer.rivet,spacer.LOAD_SHA
COMMON_SHA,TRANSFER_SHA,SADDLE_SHA=spacer.COMMON_SHA,spacer.TRANSFER_SHA,spacer.SADDLE_SHA
CONTROL_SHA="7d6a7e0a4e5757010933ba362096080a6ba55605010da7c3a7f4c30b36a17162"
SCHEDULES=(12,16,20)
ARCHIVE=spacer.ARCHIVE.with_name("embodiment-spacer-paired-schedule-v1.json")


def summarize(legs, release, ticks):
    state=release
    measured=[]
    failures=[]
    for i,leg in enumerate(legs):
        state=control16.terminal(leg,state,ticks)
        run=leg["run"]
        if run:
            measured.append(run)
        if leg["status"]!="passed":
            failures.append(dict(index=i,status=leg["status"],gates=[g for g,v in (leg["gates"] or {}).items() if not v]))
    return dict(completed=len(legs)==2 and state is not None,planned_s=2*ticks/32,
                observed_s=sum(run["trace"][-1]["time_s"] for run in measured),
                failures=failures,statuses=[leg["status"] for leg in legs],
                errors_mm=[leg["run"]["trace"][-1]["error_m"]*1000 if leg["run"] else None for leg in legs],
                requested_nm=max((run["peak_requested_nm"] for run in measured),default=None),
                stress_pa=max((run["stress_pa"] for run in measured),default=None),
                displacement_m=max((run["displacement_m"] for run in measured),default=None),
                min_gap_mm=min((run["min_gap_mm"] for run in measured),default=None),
                clips=sum(run["clipped_commands"] for run in measured) if measured else None,
                traces=[leg["run"]["trace_sha256"] if leg["run"] else None for leg in legs])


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

    def execute(arm, state, goal, control, movement, measure, ticks):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        proof=spacer.geometric_request(goal,tool,groups,grid_points,bank)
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
        run=movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,ticks,inertia,protocol)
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
    control=pin(spacer.ARCHIVE,CONTROL_SHA)
    if (control["exclusions_sha256"]!=source.digest(bank) or control["model_sha256"]!=source.digest(model)
        or control["corrected_release_sha256"]!=corrected_route.RELEASE_SHA or control["nominal_commission_sha256"]!=LOAD_SHA
        or control["task_gates"]!=sorted(expected) or control["limits"]!=protocol["limits"]
        or control["task"]["ticks_per_mark"]!=16 or control["selection_status"]!="selected"):
        raise ValueError("Different spacer protocol")
    goals=control["task"]["goals_mm"]
    if len(goals)!=2:
        raise ValueError("Expected the registered ordered pair")
    outcomes={}
    for wall,plant,movement in [("3.9",arm,corrected.movement),("4.0",controller_arm,replay.movement)]:
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
        baseline=control["outcomes"][wall]
        design=source.transfer.wall.properties(plant)["design_sha256"]
        if baseline["design_sha256"]!=design or baseline["release"]!=releases[wall]:
            raise ValueError("Unmatched release or design")
        schedules={}
        for ticks in SCHEDULES:
            state=releases[wall]
            legs=[]
            for index,xyz in enumerate(goals):
                goal=[v/1000 for v in xyz]
                leg=baseline["legs"][index] if ticks==16 else execute(plant,state,goal,expected,movement,measure,ticks)
                if leg["goal_m"]!=goal or (index==0 and leg["policy"]!=baseline["legs"][index]["policy"]):
                    raise ValueError("Changed fixed goal or first policy command")
                state=control16.terminal(leg,state,ticks)
                legs.append(leg)
            schedules[str(ticks)]=dict(summary=summarize(legs,releases[wall],ticks),
                                       legs=legs if ticks!=16 else None,source="archive" if ticks==16 else "replay")
        shortest=next((t for t in SCHEDULES if schedules[str(t)]["summary"]["completed"]),None)
        outcomes[wall]=dict(design_sha256=design,release_sha256=source.digest(releases[wall]),
                            schedules=schedules,shortest_passing_ticks=shortest)
    return dict(schema="daedalus.spacer_paired_schedule.v1",control_sha256=CONTROL_SHA,
                fixture_seal=control["pre_inference_seal_sha256"],goals_mm=goals,payload_kg=control["payload_kg"],
                controller_hz=32,plant_hz=256,schedules=SCHEDULES,limits=protocol["limits"],task_gates=sorted(expected),
                frozen_model_sha256=control["model_sha256"],exclusions_sha256=source.digest(bank),outcomes=outcomes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
