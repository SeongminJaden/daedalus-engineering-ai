"""Prospective paired-gauge validation on a sealed three-datum, raised isosceles fixture."""
from collections import Counter
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_triangular_commissioned_gauge as parent

trial, gauge = parent.trial, parent.gauge
source, panel, prep = parent.source, parent.panel, parent.prep
coverage, previous, recessed, previous_panel = parent.coverage, parent.previous, parent.recessed, parent.previous_panel
plate, timing = parent.plate, parent.timing
SHA="999b33b995a9da7c86d3a17894a30ad161f472b348a4ce84e73b6f795333f8ce"
ARCHIVE=parent.ARCHIVE.with_name("embodiment-raised-triangle-transfer-v1.json")
SPEC=dict(family="raised_isosceles_datum_fixture", datums_mm=[[443,168,33],[463,168,33],[453,188,33]],
          reference_ticks=24,plant_hz=256,control_hz=32,wall_mm=[3.5,4.0],payload_kg=.125,
          minimum_train_distance_m=.004,split="prospective_authored_geometry",policy="sealed_rotated_fallback")


def approach_end(report, thin):
    if thin:
        return trial.achieved(report)
    state=report["own_commissioned_state"]
    for leg in report["approach"]:
        if state!=leg["start"]:
            raise ValueError("Broken archived approach")
        if leg["status"]!="passed":
            return None
        run=leg["run"]
        if not all(leg["gates"].values()) or source.digest(run["trace"])!=run["trace_sha256"] or prep.baseline.parity.state(run["trace"][0])!=state:
            raise ValueError("Invalid achieved trace")
        state=prep.baseline.parity.state(run["trace"][-1])
    if state!=report["achieved_task_start"]:
        raise ValueError("Unverified release")
    return state


def audit():
    pin=source.radial.previous.pinned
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
    seal=source.digest([SPEC,SHA,gauge.SHA,model,bank])
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    if protocol["limits"]!=thick["limits"] or thick["limits"]!=donor["limits"]:
        raise ValueError("Limits changed")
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

    def execute(state,goal,control,rotate):
        row=dict(goal_m=goal,start=state,status="blocked",policy=None,ik=None,run=None,gates=None)
        if state is None:
            return row
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        delta=np.subtract(goal,tool)
        try:
            panel.axis.edge.reject_overlap(goal,tool,bank)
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
        run=prep.movement(arm,measure,state,ik["retarget_q_rad"],goal,24,inertia,protocol)
        if set(run["checks"])!=set(control)|timing.COMMISSIONING_DIAGNOSTICS:
            raise ValueError("Gate set mismatch")
        gates={k:run["checks"][k] for k in control}
        return dict(row,ik=ik,run=run,gates=gates,status="passed" if all(gates.values()) else "failed")

    cases={}
    for wall in SPEC["wall_mm"]:
        thin=wall==3.5
        state=approach_end(before if thin else thick,thin)
        arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,wall))
        properties=source.transfer.wall.properties(arm)
        design=thick["donor_design_sha256"] if thin else thick["design_sha256"]
        if properties["design_sha256"]!=design or (thin and source.digest(state)!=donor["start_sha256"]):
            raise ValueError("Invalid assembly or release")
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        marks=[execute(state,[v/1000 for v in xyz],expected,True) for xyz in SPEC["datums_mm"]]
        cases[str(wall)]=dict(design_sha256=design,start_sha256=source.digest(state) if state else None,
            marks=marks,totals=dict(Counter(m["status"] for m in marks)),denominator=len(marks))
    return dict(schema="daedalus.raised_triangle_transfer.v1",spec=SPEC,seal_sha256=seal,
                sources={parent.ARCHIVE.name:SHA,trial.ARCHIVE.name:gauge.SHA,previous.ARCHIVE.name:coverage.study.SHA},
                model_sha256=source.digest(model),training_hashes=donor["training_hashes"],limits=protocol["limits"],
                exclusion_sha256=source.digest(bank),exclusion_counts=dict(goals=len(bank[0]),displacements=len(bank[1])),cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
