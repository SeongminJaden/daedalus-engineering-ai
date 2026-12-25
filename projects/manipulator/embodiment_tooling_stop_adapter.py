"""Train-only planar rotation augmentation of the cube residual support, with prospective execution."""
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_keyed_plate_codesign as previous

panel=previous.panel
source=panel.source
SHA="b59540680903dd24b3e1ed6ff956df7c6170e18ad39819497db99c1da814664d"
ARCHIVE=previous.ARCHIVE.with_name("embodiment-tooling-stop-adapter-v1.json")
SPEC=dict(family="tooling_stop_position",split="prospective_synthetic_evaluation",goal_m=[.461,.185,.038],
          ticks=16,control_hz=32,plant_hz=256,payload_kg=.125)


def fit(original):
    rows=original["train_rows"]
    parent=original["model"]
    teacher=source.radial.bc.teacher()
    if (source.digest(rows)!=parent["training_sha256"] or source.digest(parent)!=original["model_sha256"]
            or parent["split"]!="synthetic_train" or len(rows)!=8 or teacher["content_sha256"]!=parent["teacher_sha256"]):
        raise ValueError("Training source or teacher mismatch")
    c=math.sqrt(.5)
    rotation=np.array([[c,-c,0],[c,c,0],[0,0,1]])
    extra=[]
    for index,r in enumerate(rows):
        delta=np.array(r["delta_m"])
        label=np.array(r["label_m"])
        if not np.allclose(label,teacher["gain"]*delta,atol=1e-14,rtol=0):
            raise ValueError("Teacher is not rotation equivariant")
        new=rotation@delta
        extra.append(dict(source_index=index,tool_xyz=r["tool_xyz"],goal_m=(np.array(r["tool_xyz"])+new).tolist(),
                          delta_m=new.tolist(),label_m=(rotation@label).tolist()))
    combined=rows+extra
    x=np.array([r["delta_m"] for r in combined])
    y=np.array([r["label_m"] for r in combined])
    matrix,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@matrix,y,rtol=0,atol=1e-14):
        raise ValueError("Invalid displacement fit")
    hull=ConvexHull(x)
    model=dict(schema="daedalus.rotated_cube_extension.v1",split="synthetic_train",parent_sha256=original["model_sha256"],
               training_sha256=source.digest(combined),teacher_sha256=parent["teacher_sha256"],rotation=rotation.tolist(),
               matrix=matrix.tolist(),facets=hull.equations.tolist(),boundary_guard_m=parent["boundary_guard_m"])
    return model,combined,dict(original_m3=ConvexHull(x[:8]).volume,augmented_m3=hull.volume)


def audit():
    pin=source.radial.previous.pinned
    original=pin(panel.cube.ARCHIVE,panel.focus.gasket.replay.SHA)
    model,training,volumes=fit(original)
    seal=source.digest([model,SPEC])
    before=pin(previous.ARCHIVE,SHA)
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
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev,before])
    part=panel.rail.edge.panel.choice.AK10
    case=dev["cases"][part]
    identity=case["identity"]
    state=case["families"]["clip_seat"]["legs"][0]["start"]
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,3.5))
    if source.digest(state)!=identity["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=identity["arm_sha256"]:
        raise ValueError("Wrong assembly or achieved commissioning release")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal=SPEC["goal_m"]
    report=dict(schema="daedalus.tooling_stop_adapter.v1",sources=[SHA,previous.SHA,panel.focus.gasket.replay.SHA],
                protocol=SPEC,seal_sha256=seal,model=model,model_sha256=source.digest(model),training=training,hull_volume=volumes,
                identity=identity,start=state,request=dict(tool_xyz=tool,goal_xyz=goal),limits=dev["limits"],exclusions_sha256=source.digest(bank),
                modes={},executions={})
    try:
        panel.axis.edge.reject_overlap(goal,tool,bank)
        report["training_separation"]=panel.cube.separation(training,goal,np.subtract(goal,tool))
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
