"""Prospective one-datum positioning transfer of the frozen bayonet wall decision."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_achieved_wall_choice as choice
from . import embodiment_bayonet_wall_first_mark as mark

source, task = mark.source, mark.task
SHA = "80dcf7d019dedb2c4d27811ce7fa6c794b49bb4f859353c3d457c39957a1cc55"
ARCHIVE = choice.ARCHIVE.with_name("embodiment-bracket-datum-transfer-v1.json")
SPEC = dict(family="bracket_inspection_datum",split="authored_prospective_evaluation",goal_xyz=[.449,.176,.041],
            duration_ticks=16,control_hz=32,plant_hz=256,payload_kg=.125,cap_nm=3.5,
            selection_requirement="nominal_only",choice_sha256=SHA)


def audit():
    pin = source.radial.previous.pinned
    selection = pin(choice.ARCHIVE,SHA)
    selected = selection["decisions"][SPEC["selection_requirement"]]["selected"]
    seal = source.digest([SPEC,selected,selection["designs"][selected]["design_sha256"]])
    bayonet = pin(task.ARCHIVE,mark.TASK_SHA)
    prep = pin(mark.prep.ARCHIVE,mark.PREFIX_SHA)
    part = prep["identity"]["drive"]
    thin_sha = mark.prep.baseline.contact.timegrid.parent.touch.parent.PREFIX_SHA
    thin = pin(mark.prep.baseline.parity.ARCHIVE,thin_sha)["cases"][part]
    thin_state = bayonet["task"]["cases"][part]["modes"]["adapted"]["legs"][0]["start"]
    if (thin["proven_release_sha256"] != source.digest(thin_state) or not all(thin["hold"]["checks"].values())
            or prep["limits"]!=selection["limits"] or prep["limits"]["torque_cap_nm"]!=SPEC["cap_nm"]):
        raise ValueError("Unqualified release or mismatched limits")
    sealed,_,matched,trained,face=task.focus.gasket.sealed_inputs()
    docs={name:pin(ARCHIVE.with_name(name),sha) for name,sha in face["sources"].items()}
    known=[{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if task.axis.edge.coordinates(g)]
    prior=[pin(task.development.collar.experiment.ARCHIVE,task.development.collar.RESULT_SHA),
           pin(task.focus.ARCHIVE,task.history.FOCUS_SHA),pin(task.focus.gasket.ARCHIVE,task.focus.pooled.gasket.RESULT_SHA)]
    bank=task.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*prior,bayonet])
    if (sealed["policy_sha256"]!=thin["identity"]["policy_sha256"] or
            any(sealed[k]!=SPEC[k] for k in ("payload_kg","plant_hz","control_hz"))):
        raise ValueError("Different policy or task clock")
    goal=SPEC["goal_xyz"]
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases={}
    for w,state,identity,commission_sha in (("3.5",thin_state,thin["identity"],thin_sha),
                                          ("4.0",mark.checked_release(prep),prep["identity"],mark.PREFIX_SHA)):
        arm=source.transfer.wall.section_arm(donor,(40,80,float(w)))
        design_sha=source.transfer.wall.properties(arm)["design_sha256"]
        if design_sha!=selection["designs"][w]["design_sha256"] or design_sha!=identity["arm_sha256"] or identity["drive"]!=part:
            raise ValueError("Different development design or drive")
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        info=dict(start=state,start_sha256=source.digest(state),design_sha256=design_sha,commission_sha256=commission_sha,
                  request=dict(tool_xyz=tool,goal_xyz=goal))
        try:
            task.axis.edge.reject_overlap(goal,tool,bank)
            spacing=task.cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
        except ValueError as exc:
            cases[w]=dict(info,status="excluded",reason=str(exc),ik=None,decision=None,run=None)
            continue
        decision=task.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
        decision=task.axis.learned.infer(decision,docs[task.axis.learned.ARCHIVE.name]["model"],tool,goal)
        ext=task.axis.learned.infer(decision,docs[task.axis.ARCHIVE.name]["model"],tool,goal)
        if ext is not decision and ext["command_m"] is not None:
            ext=dict(ext,branch="axis_augmented_linear")
        decision=task.cube.extend(ext,trained["model"],tool,goal)
        measure=mark.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        result=task.rail.edge.execute(arm,state,goal,decision,measure,identity["inertia_kg_m2"],prep["limits"])
        cases[w]=dict(info,training_separation=spacing,**result)
    return dict(schema="daedalus.bracket_datum_transfer.v1",protocol=SPEC,selection_sha256=seal,
                selected_wall=selected,selected_outcome=cases[selected]["status"],cases=cases,limits=prep["limits"],
                task_sha256=source.digest([SPEC["family"],goal]),policy_sha256=sealed["policy_sha256"],
                training_sha256=trained["model"]["training_sha256"],exclusion_bank_sha256=source.digest(bank),
                bank_sizes=[len(x) for x in bank],bayonet_task_sha256=bayonet["task"]["task_sha256"],
                contact=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
