"""Empirical task-class design selection with one prospective cable-guide positioning evaluation."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bracket_datum_transfer as parent

source, task, mark, choice = parent.source, parent.task, parent.mark, parent.choice
SHA = "84fa45b8d48c9bd3c48dfbe19ff446048c17f756a0e0e20ee385542ccd9f6390"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-cable-guide-wall-selection-v1.json")
SPEC = dict(family="cable_guide_alignment_datum",task_class="free_space",split="prospective_authored_evaluation",
            goal_xyz=[.453,.178,.035],duration_ticks=16,control_hz=32,plant_hz=256,payload_kg=.125,cap_nm=3.5)


def fit_rule(contact, bracket):
    if (bracket["protocol"]["choice_sha256"] != parent.SHA or bracket["bayonet_task_sha256"]!=contact["task_sha256"]
            or bracket["limits"]!=contact["limits"] or bracket["task_sha256"]==contact["task_sha256"]
            or set(bracket["cases"])!=set(contact["designs"])):
        raise ValueError("Different development populations or limits")
    evidence = {"nominal_contact":{}, "free_space":{}}
    for wall,design in contact["designs"].items():
        b=bracket["cases"][wall]
        if design["design_sha256"]!=b["design_sha256"]:
            raise ValueError("Development assembly mismatch")
        evidence["nominal_contact"][wall]=design["cases"].get("nominal",{}).get("raw_eligible")
        run=b["run"]
        if run is not None and (run["passed"]!=all(run["checks"].values())
                                or (b["status"]=="passed")!=run["passed"]
                                or source.digest(run["trace"])!=run["trace_sha256"]):
            raise ValueError("Contradictory development positioning result")
        evidence["free_space"][wall]=None if run is None else run["passed"]
    picks={}
    for category,results in evidence.items():
        eligible=[w for w,v in results.items() if v is True]
        picks[category]=min(eligible,key=lambda w:(contact["designs"][w]["forearm_mass_kg"],w),default=None)
    return dict(picks=picks,evidence=evidence,development_sha256=[parent.SHA,SHA])


def audit():
    pin=source.radial.previous.pinned
    selection=pin(choice.ARCHIVE,parent.SHA)
    bracket=pin(parent.ARCHIVE,SHA)
    rule=fit_rule(selection,bracket)
    selected=rule["picks"].get(SPEC["task_class"])
    if SPEC["family"]==bracket["protocol"]["family"] or SPEC["goal_xyz"]==bracket["protocol"]["goal_xyz"]:
        raise ValueError("Repeated development family or goal")
    seal=source.digest([rule,SPEC,selected])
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
    bank=task.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*prior,bayonet,bracket])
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
    unconditional=rule["picks"]["nominal_contact"]
    def status(wall):
        return cases[wall]["status"] if wall is not None else "unassessed"
    return dict(schema="daedalus.cable_guide_wall_selection.v1",spec=SPEC,rule=rule,selection_sha256=seal,
                selected_wall=selected,selected_status=status(selected),contact_only_wall=unconditional,
                contact_only_status=status(unconditional),cases=cases,limits=selection["limits"],
                task_sha256=source.digest([SPEC["family"],goal]),policy_sha256=sealed["policy_sha256"],
                training_sha256=trained["model"]["training_sha256"],bank_sha256=source.digest(bank),
                bank_sizes=[len(x) for x in bank],contact=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
