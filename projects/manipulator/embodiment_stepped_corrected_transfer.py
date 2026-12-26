"""Evaluate the two unused stepped marks as independent branches from the keyed handoff."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_thin_plant as replay
from . import embodiment_stepped_gravity_correction as corrected
from . import embodiment_stepped_corrected_route as corrected_route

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
ARCHIVE=heavy.ARCHIVE.with_name("embodiment-stepped-corrected-transfer-v1.json")


ROUTE_SHA="c928da7964b0abd6db3014c7931996d40241f5a516352dbceea4a6016a004519"


def summary(leg):
    run=leg["run"]
    if run is None:
        return None
    return dict(trace_sha256=run["trace_sha256"],status=leg["status"],error_m=run["trace"][-1]["error_m"],
                stress_pa=run["stress_pa"],requested_nm=run["peak_requested_nm"],min_gap_mm=run["min_gap_mm"])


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
        run=corrected.movement(arm,controller_arm,measure,state,ik["retarget_q_rad"],goal,16 if rotate else 24,inertia,protocol)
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


    receipt=pin(corrected_route.ARCHIVE,ROUTE_SHA)
    release=pin(corrected.ARCHIVE,receipt["commissioning_sha256"])
    state=corrected_route.validated_release(release)
    if receipt["release"]!=state or receipt["actual_design_sha256"]!=actual or receipt["controller_design_sha256"]!=controller:
        raise ValueError("Changed approach or plant identity")
    if (receipt["frozen_model_sha256"]!=source.digest(model) or receipt["limits"]!=protocol["limits"]
        or receipt["exclusions_sha256"]!=source.digest(bank) or receipt["correction_cap_nm"]!=corrected.BIAS_LIMIT_NM
        or receipt["gain"]!=1 or receipt["payload_kg"]!=replay.payload.MASS):
        raise ValueError("Changed frozen policy, exclusion bank or controller")
    for leg in receipt["legs"][:2]:
        state=control16.terminal(leg,state,24)
    governing=receipt["site"]
    if receipt["legs"][2]["start"]!=state or governing!=common["site"]:
        raise ValueError("Archived governing mark used a different start")
    measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    controls=stepped["cases"]["4.0"]
    nominal_state=nominal["release"]
    for leg in route["routes"]["4.0"]["approach"]:
        nominal_state=control16.terminal(leg,nominal_state,24)
    if source.digest(nominal_state)!=controls["start_sha256"] or stepped["task"]!=heavy.TASK:
        raise ValueError("Nominal fixture protocol mismatch")
    tolerance=pin(replay.tol.ARCHIVE,replay.SHA)
    variant=tolerance["gauges"]["4.0"]["variants"]["3.9"]
    if variant["geometry_sha256"]!=actual or tolerance["source_150g_sha256"]!=receipt["nominal_mark_source_sha256"]:
        raise ValueError("Mass evidence mismatch")
    legs=[]
    nominal_rows=[]
    new_sites=[]
    for index,xyz in enumerate(stepped["task"]["datums_mm"]):
        control=controls["marks"][index]
        goal=[v/1000 for v in xyz]
        if control["goal_m"]!=goal or set(control["gates"])!=set(expected):
            raise ValueError("Changed mark or gates")
        control16.terminal(control,nominal_state,16)
        nominal_rows.append(dict(site=index,goal_m=goal,run=summary(control)))
        if index==governing:
            leg=receipt["legs"][2]
        else:
            new_sites.append(index)
            leg=execute(state,goal,expected,True)
        if leg["goal_m"]!=goal:
            raise ValueError("Mismatched corrected mark")
        control16.terminal(leg,state,16)
        legs.append(leg)
    if len(new_sites)!=2:
        raise ValueError("Expected exactly two remaining fixture marks")
    contexts={name:dict(caps=v["caps"],selected_nominal_wall=v["wall"],
                        candidate=heavy.evaluate(legs,variant["mass_kg"],v["caps"]),
                        nominal=heavy.evaluate(controls["marks"],controls["mass_kg"],v["caps"]))
              for name,v in stepped["bindings"].items()}
    return dict(schema="daedalus.stepped_corrected_transfer.v1",route_sha256=ROUTE_SHA,
                original_fixture_sha256=receipt["nominal_mark_source_sha256"], tolerance_sha256=replay.SHA,
                source_task=stepped["task"],usage="retrospective within-fixture transfer; shared approach",
                new_sites=new_sites,prior_site=governing,corrected_handoff=state,nominal_handoff_sha256=source.digest(nominal_state),
                approach_trace_sha256=[r["run"]["trace_sha256"] if r["run"] else None for r in receipt["legs"][:2]],
                frozen_policy_sha256=source.digest(model),exclusions_sha256=source.digest(bank),
                actual_design_sha256=actual,nominal_design_sha256=controller, limits=protocol["limits"],
                mass_kg=variant["mass_kg"],nominal_mass_kg=controls["mass_kg"],nominal=nominal_rows,
                marks={str(i):legs[i] for i in new_sites},prior_mark_trace_sha256=receipt["legs"][2]["run"]["trace_sha256"],
                contexts=contexts)
if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
