"""Prospective timing transfer to three independent triangular-plate datums from one achieved release."""
from collections import Counter
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_four_hole_timing as timing

plate = timing.plate
prep = timing.prep
source, panel, previous = plate.source, plate.panel, plate.previous
coverage, recessed, previous_panel = plate.coverage, plate.recessed, plate.previous_panel
SHA = "761e20c9d012f91abd94932b681951d445088ad62f473e66a6e59cc258c5d645"
ARCHIVE = plate.ARCHIVE.with_name("embodiment-triangular-plate-validation-v1.json")
SPEC = dict(family="three_datum_triangular_plate", datums_mm=[[441,171,30],[465,171,30],[453,189,30]],
            approach="cubemars_ak10_9_v2_kv60/24", drive=plate.SPEC["drive"], schedules_ticks=[16,24],
            control_hz=32, plant_hz=256, payload_kg=.125, training_minimum_m=.004,
            split="prospective_authored_fixture", required_per_policy_schedule=3)


def achieved(evidence):
    key = SPEC["approach"]
    family = evidence["evaluation"][key]
    identity = evidence["identities"][SPEC["drive"]]
    if (evidence["picks"]["torque_reserved"] != key or evidence["scores"]["torque_reserved"] != "passed"
            or family["ticks"] != 24 or family["part"] != SPEC["drive"] or len(family["legs"]) != 2):
        raise ValueError("Unverified approach protocol")
    state_hash = identity["start_sha256"]
    for leg in family["legs"]:
        run = leg["run"]
        if (leg["status"] != "passed" or not all(leg["gates"].values()) or run["trace"][-1]["tick"] != 24
                or source.digest(run["trace"]) != run["trace_sha256"]
                or source.digest(leg["start"]) != state_hash
                or prep.baseline.parity.state(run["trace"][0]) != leg["start"]):
            raise ValueError("Invalid achieved approach")
        state = prep.baseline.parity.state(run["trace"][-1])
        state_hash = source.digest(state)
    return state


def audit():
    pin=source.radial.previous.pinned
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
    selection=pin(timing.ARCHIVE,SHA)
    plate_record=pin(plate.ARCHIVE,timing.SHA)
    chosen=selection["development_ticks"]
    if chosen!={"adapted":24,"frozen":None} or selection["model_sha256"]!=source.digest(model):
        raise ValueError("Changed development decision or policy")
    seal=source.digest([SHA,model,SPEC,chosen])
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
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,3.5))
    measure=panel.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases={}
    part=SPEC["drive"]
    identity=dev["cases"][part]["identity"]
    if source.transfer.wall.properties(arm)["design_sha256"]!=identity["arm_sha256"]:
        raise ValueError("Wrong assembly")
    state=achieved(before)
    if (identity!=before["identities"][part] or any(state==case["start"] for family in plate_record["cases"].values()
            for case in family.values())):
        raise ValueError("Drive identity mismatch or repeated development approach")
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    if protocol["limits"]!=dev["limits"] or selection["limits"]!=dev["limits"]:
        raise ValueError("Physical limits changed")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    for index,xyz in enumerate(SPEC["datums_mm"]):
        goal=[v/1000 for v in xyz]
        delta=np.subtract(goal,tool)
        spacing={k:recessed.distances(rows,goal,delta) for k,rows in groups.items()}
        nearest=min(float(np.linalg.norm(delta-np.asarray(r["delta_mm"])/1000)) for r in diagnostic["rows"])
        report=dict(training_separation=spacing,nearest_grid_delta_m=nearest,identity=identity,start=state,
                    request=dict(tool_xyz=tool,goal_xyz=goal),modes={},executions={})

        cases[str(index)]=report
        try:
            panel.axis.edge.reject_overlap(goal,tool,bank)
            if nearest<=1e-12 or any(min(d.values())<SPEC["training_minimum_m"] for d in spacing.values()):
                raise ValueError("Diagnostic displacement repeated or training separation below 4 mm")
        except ValueError as exc:
            report["modes"]={k:dict(status={"16":"excluded","24":"excluded"},reason=str(exc),decision=None,execution_key=None) for k in ("frozen","adapted")}
            continue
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
        for mode,decision in (("frozen",frozen),("adapted",adapted)):
            command=decision["command_m"]
            key=None
            statuses={"16":"abstained","24":"abstained"}
            if command is not None:
                key=source.digest([identity,state,goal,command])
                if key not in report["executions"]:
                    control=panel.rail.edge.execute(arm,state,goal,decision,measure,identity["inertia_kg_m2"],dev["limits"])
                    extended=None
                    gates=None
                    result=control["status"]
                    if control["run"] is not None:
                        extended=prep.movement(arm,measure,state,control["ik"]["retarget_q_rad"],goal,24,
                                               identity["inertia_kg_m2"],protocol)
                        registered=control["run"]["checks"]
                        if set(extended["checks"])!=set(registered)|timing.COMMISSIONING_DIAGNOSTICS:
                            raise ValueError("Unmatched registered gates")
                        gates={k:extended["checks"][k] for k in registered}
                        result="passed" if all(gates.values()) else "failed"
                    report["executions"][key]=dict(control=control,extended=extended,extended_gates=gates,
                        statuses={"16":control["status"],"24":result})
                statuses=report["executions"][key]["statuses"]
            report["modes"][mode]=dict(status=statuses,decision=decision,execution_key=key)
    totals={mode:{str(t):dict(Counter(c["modes"][mode]["status"][str(t)] for c in cases.values()))
                  for t in SPEC["schedules_ticks"]} for mode in ("frozen","adapted")}
    return dict(schema="daedalus.triangular_plate_validation.v1",protocol=SPEC,seal_sha256=seal,development_ticks=chosen,
                source_sha256=SHA,approach_sha256=coverage.study.SHA,approach_trace_sha256=before["evaluation"][SPEC["approach"]]["legs"][-1]["run"]["trace_sha256"],
                start_sha256=source.digest(state),model_sha256=source.digest(model),training_hashes=prior["training_hashes"],
                exclusion_sha256=source.digest(bank),limits=dev["limits"],cases=cases,totals=totals)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
