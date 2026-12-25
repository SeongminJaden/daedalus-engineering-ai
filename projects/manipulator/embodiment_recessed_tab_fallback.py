"""Prospective support-informed recessed-tab positioning trial using the sealed rotated fallback."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_adapter_coverage as coverage

panel,source,previous=coverage.panel,coverage.source,coverage.study.previous
SHA="70eef9f8c36316660768e3c6e543aa5c3dc768b59d946aed2f49ab9ce7ab8adb"
ARCHIVE=coverage.ARCHIVE.with_name("embodiment-recessed-tab-fallback-v1.json")
SPEC=dict(family="recessed_tab_datum",goal_m=[.427,.180,.033],ticks=16,control_hz=32,plant_hz=256,payload_kg=.125,
          split="prospective_support_informed_evaluation",training_minimum_m=.004)


def distances(rows,goal,delta):
    goals=[]
    deltas=[]
    for row in rows:
        target=row.get("goal_m",row.get("goal_xyz"))
        goals.append(np.linalg.norm(np.subtract(goal,target)))
        if "delta_mm" in row:
            displacement=np.asarray(row["delta_mm"])/1000
        elif "delta_m" in row:
            displacement=row["delta_m"]
        else:
            displacement=np.subtract(target,row["tool_xyz"])
        deltas.append(np.linalg.norm(np.subtract(delta,displacement)))
    return dict(goal_m=float(min(goals)),delta_m=float(min(deltas)))


def audit():
    pin=source.radial.previous.pinned
    diagnostic=pin(coverage.ARCHIVE,SHA)
    adaptation=pin(coverage.study.ARCHIVE,coverage.ADAPTER_SHA)
    original=pin(panel.cube.ARCHIVE,panel.focus.gasket.replay.SHA)
    model=adaptation["model"]
    if (diagnostic["counts"]["added"]!=8 or diagnostic["source_sha256"]!=coverage.ADAPTER_SHA
            or source.digest(model)!=diagnostic["model_sha256"] or model["parent_sha256"]!=original["model_sha256"]
            or source.digest(adaptation["training"])!=model["training_sha256"]):
        raise ValueError("Incompatible frozen models or support diagnostic")
    seal=source.digest([SHA,model,SPEC])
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
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev,before,adaptation,diagnostic])
    part=panel.rail.edge.panel.choice.AK10
    case=dev["cases"][part]
    identity=case["identity"]
    state=case["families"]["clip_seat"]["legs"][0]["start"]
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,3.5))
    if source.digest(state)!=identity["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=identity["arm_sha256"]:
        raise ValueError("Wrong assembly or achieved commissioning release")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal=SPEC["goal_m"]
    delta=np.subtract(goal,tool)
    lateral=docs["embodiment-radial-lateral-adaptation-v1.json"]
    name="embodiment-behavior-clone-train-v1.json"
    train=pin(ARCHIVE.with_name(name),lateral["sources"][name])
    groups=dict(terrace_dogleg=[s for e in train["episodes"] for s in e["samples"]],
                lateral=lateral["training"]["rows"],octant=docs[panel.axis.learned.ARCHIVE.name]["training_records"],
                axial=docs[panel.axis.ARCHIVE.name]["derived_training_records"],cube=adaptation["training"])
    spacing={k:distances(rows,goal,delta) for k,rows in groups.items()}
    nearest=min(float(np.linalg.norm(delta-np.asarray(r["delta_mm"])/1000)) for r in diagnostic["rows"])
    report=dict(schema="daedalus.recessed_tab_fallback.v1",protocol=SPEC,seal_sha256=seal,diagnostic_sha256=SHA,
                adapter_sha256=coverage.ADAPTER_SHA,parent_model_sha256=original["model_sha256"],model_sha256=source.digest(model),
                training_hashes={k:source.digest(rows) for k,rows in groups.items()},training_separation=spacing,
                nearest_grid_delta_m=nearest,identity=identity,start=state,request=dict(tool_xyz=tool,goal_xyz=goal),
                limits=dev["limits"],exclusions_sha256=source.digest(bank),modes={},executions={})
    try:
        panel.axis.edge.reject_overlap(goal,tool,bank)
        if nearest<=1e-12 or any(min(d.values())<SPEC["training_minimum_m"] for d in spacing.values()):
            raise ValueError("Diagnostic displacement repeated or training separation below 4 mm")
    except ValueError as exc:
        report["modes"]={k:dict(status="excluded",reason=str(exc),decision=None,execution_key=None) for k in ("frozen","adapted")}
        return report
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
    measure=panel.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    for mode,decision in (("frozen",frozen),("adapted",adapted)):
        key=None
        status="abstained"
        if decision["command_m"] is not None:
            key=source.digest([identity,state,goal,decision["command_m"]])
            if key not in report["executions"]:
                report["executions"][key]=panel.rail.edge.execute(arm,state,goal,decision,measure,identity["inertia_kg_m2"],dev["limits"])
            status=report["executions"][key]["status"]
        report["modes"][mode]=dict(status=status,decision=decision,execution_key=key)
    return report


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
