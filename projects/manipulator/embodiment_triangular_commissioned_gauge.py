"""Closed-loop triangular datums following the thicker arm's own commissioned release and keyed approach."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_triangular_gauge_choice as gauge
from . import embodiment_rail_wall_codesign as commissioning

trial = gauge.plate
source, panel, prep = trial.source, trial.panel, trial.prep
coverage, previous, recessed, previous_panel = trial.coverage, trial.previous, trial.recessed, trial.previous_panel
plate, timing = trial.plate, trial.timing
SHA = "28fbc4f53ba87285d69494dfbfee240bfe3627a98325c258a409d44f026d1c63"
COMMISSION_SHA = "c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d"
ARCHIVE = trial.ARCHIVE.with_name("embodiment-triangular-commissioned-gauge-v1.json")


def release(candidate):
    move,hold = candidate["movement"],candidate["hold"]
    for run,count in ((move,64),(hold,16)):
        if run["trace"][-1]["tick"]!=count or source.digest(run["trace"])!=run["trace_sha256"]:
            raise ValueError("Changed commissioning trace")
    if (prep.baseline.parity.state(move["trace"][-1])!=prep.baseline.parity.state(hold["trace"][0])
            or prep.baseline.parity.state(hold["trace"][-1])!=candidate["released_state"]):
        raise ValueError("Broken commissioning handoff")
    if not all(move["checks"][k] for k in commissioning.commission.MOTION_GATES) or not all(hold["checks"].values()):
        return None
    return candidate["released_state"]


def audit():
    pin=source.radial.previous.pinned
    donor=pin(trial.ARCHIVE,gauge.SHA)
    fixed=pin(gauge.ARCHIVE,SHA)
    own=pin(commissioning.ARCHIVE,COMMISSION_SHA)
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
    part=trial.SPEC["drive"]
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,4.))
    props=source.transfer.wall.properties(arm)
    measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    inertia=own["rotor_inertia_kg_m2"]
    if (props!=own["properties"]["4.0"] or props!=fixed["gauges"]["4.0"]["geometry"] or own["part"]!=part or
        own["payload_kg"]!=trial.SPEC["payload_kg"] or own["limits"]!=donor["limits"] or protocol["limits"]!=own["limits"] or
        source.digest(bank)!=donor["exclusion_sha256"] or fixed["source_sha256"]!=gauge.SHA or
        donor["model_sha256"]!=source.digest(model) or inertia!=before["identities"][part]["inertia_kg_m2"]):
        raise ValueError("Wall, plant, policy or task lineage mismatch")
    keyed=before["evaluation"][trial.SPEC["approach"]]
    keyed_bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev])
    if source.digest(keyed_bank)!=before["evaluation_bank_sha256"]:
        raise ValueError("Unexpected keyed approach exclusions")
    state=release(own["candidate"])
    initial=state
    state_of=prep.baseline.parity.state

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
            panel.axis.edge.reject_overlap(goal,tool,bank if rotate else keyed_bank)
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

    approach=[]
    for leg in keyed["legs"]:
        goal=leg["goal_m"]
        if decide(leg["request"]["tool_xyz"],goal,False)!=leg["decision"]:
            raise ValueError("Donor approach decision parity")
        r=execute(state,goal,leg["gates"],False)
        approach.append(r)
        state=state_of(r["run"]["trace"][-1]) if r["status"]=="passed" else None
    cases={}
    for site,c in donor["cases"].items():
        mode=c["modes"]["adapted"]
        goal=c["request"]["goal_xyz"]
        if decide(c["request"]["tool_xyz"],goal,True)!=mode["decision"]:
            raise ValueError("Donor task decision parity")
        run=c["executions"][mode["execution_key"]]["extended"]
        gates=c["executions"][mode["execution_key"]]["extended_gates"]
        cases[site]=dict(donor=dict(status=mode["status"]["24"],trace_sha256=run["trace_sha256"],
            terminal_error_m=run["trace"][-1]["error_m"],peak_requested_nm=run["peak_requested_nm"],
            stress_pa=run["stress_pa"],displacement_m=run["displacement_m"],clipped_commands=run["clipped_commands"]),
            revised=execute(state,goal,gates,True))
    return dict(schema="daedalus.triangular_commissioned_gauge.v1",sources={trial.ARCHIVE.name:gauge.SHA,
            gauge.ARCHIVE.name:SHA,commissioning.ARCHIVE.name:COMMISSION_SHA,previous.ARCHIVE.name:coverage.study.SHA},
            design_sha256=props["design_sha256"],donor_design_sha256=own["properties"]["3.5"]["design_sha256"],
            policy_sha256=donor["model_sha256"],task_seal_sha256=donor["seal_sha256"],limits=protocol["limits"],
            donor_task_start_sha256=donor["start_sha256"],own_commissioned_state=initial,
            commissioning_trace_sha256=[own["candidate"][p]["trace_sha256"] for p in ("movement","hold")],
            approach=approach,achieved_task_start=state,cases=cases,split="reused_triangular_development")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
