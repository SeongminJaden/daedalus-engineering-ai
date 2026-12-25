"""Prospective four-case panel for the frozen rotated fallback and its original cascade."""
from collections import Counter
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_recessed_tab_fallback as recessed

coverage,panel,source,previous=recessed.coverage,recessed.panel,recessed.source,recessed.previous
SHA="9deb527756f6d6ae2c7c01ce0a9ba1dcb28ef04add486acae81034355a984682"
ARCHIVE=recessed.ARCHIVE.with_name("embodiment-offset-fixture-panel-v1.json")
SPEC=dict(families={"lower_pin":[.473,.181,.007],"side_flange":[.452,.203,.033]},
          drives=["cubemars_ak10_9_v2_kv60","cubemars_ak80_64_kv80"],ticks=16,control_hz=32,plant_hz=256,
          payload_kg=.125,training_minimum_m=.004,split="prospective_support_informed_evaluation")


def audit():
    pin=source.radial.previous.pinned
    prior=pin(recessed.ARCHIVE,SHA)
    diagnostic=pin(coverage.ARCHIVE,recessed.SHA)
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
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev,before,adaptation,diagnostic,prior])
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
    for part in SPEC["drives"]:
        case=dev["cases"][part]
        identity=case["identity"]
        state=case["families"]["clip_seat"]["legs"][0]["start"]
        if (source.digest(state)!=identity["start_sha256"] or
                source.transfer.wall.properties(arm)["design_sha256"]!=identity["arm_sha256"]):
            raise ValueError("Wrong assembly or drive release")
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        cases[part]={}
        for family,goal in SPEC["families"].items():
            delta=np.subtract(goal,tool)
            spacing={k:recessed.distances(rows,goal,delta) for k,rows in groups.items()}
            nearest=min(float(np.linalg.norm(delta-np.asarray(r["delta_mm"])/1000)) for r in diagnostic["rows"])
            report=dict(training_separation=spacing,nearest_grid_delta_m=nearest,identity=identity,start=state,
                        request=dict(tool_xyz=tool,goal_xyz=goal),modes={},executions={})
            cases[part][family]=report
            try:
                panel.axis.edge.reject_overlap(goal,tool,bank)
                if nearest<=1e-12 or any(min(d.values())<SPEC["training_minimum_m"] for d in spacing.values()):
                    raise ValueError("Diagnostic displacement repeated or training separation below 4 mm")
            except ValueError as exc:
                report["modes"]={k:dict(status="excluded",reason=str(exc),decision=None,execution_key=None) for k in ("frozen","adapted")}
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
                key=None
                status="abstained"
                if decision["command_m"] is not None:
                    key=source.digest([identity,state,goal,decision["command_m"]])
                    if key not in report["executions"]:
                        report["executions"][key]=panel.rail.edge.execute(arm,state,goal,decision,measure,identity["inertia_kg_m2"],dev["limits"])
                    status=report["executions"][key]["status"]
                report["modes"][mode]=dict(status=status,decision=decision,execution_key=key)

    totals={mode:dict(Counter(case["modes"][mode]["status"] for drive in cases.values() for case in drive.values()))
            for mode in ("frozen","adapted")}
    return dict(schema="daedalus.offset_fixture_panel.v1",protocol=SPEC,seal_sha256=seal,parent_sha256=SHA,
                adapter_sha256=coverage.ADAPTER_SHA,model_sha256=source.digest(model),training_hashes=prior["training_hashes"],
                exclusion_sha256=source.digest(bank),limits=dev["limits"],cases=cases,denominator_per_policy=4,totals=totals)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
