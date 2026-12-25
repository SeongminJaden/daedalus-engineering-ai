"""Continue the selected 48-tick first mark to the second registered bayonet mark."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_mark_duration_choice as choice

mark = choice.parent.mark
task, prep, source = mark.task, mark.prep, mark.source
SHA = "0a84e4e3fb631575e45f91cc76c8ac7be222f3b91661dbe32973fdce0c1b5067"
ARCHIVE = choice.ARCHIVE.with_name("embodiment-bayonet-wall-second-mark-v1.json")


def checked_handoff(prefix):
    selected = choice.select(prefix["rows"])
    if selected != prefix["selected_ticks"]:
        raise ValueError("Selection contradicts first-mark gates")
    if selected is None:
        if prefix["handoff"] is not None:
            raise ValueError("Unexpected handoff")
        return None
    row, = [r for r in prefix["rows"] if r["ticks"] == selected]
    run = row["run"]
    if (selected != 48 or row["deadline_s"] != 6.0 or run["trace"][-1]["tick"] != selected
            or row["gates"] != {k:run["checks"][k] for k in choice.GATES}
            or source.digest(run["trace"]) != run["trace_sha256"]
            or prep.baseline.parity.state(run["trace"][-1]) != prefix["handoff"]):
        raise ValueError("Invalid achieved first-mark release")
    return row


def audit():
    pin = source.radial.previous.pinned
    prefix = pin(choice.ARCHIVE, SHA)
    registered = pin(task.ARCHIVE, mark.TASK_SHA)
    initial = checked_handoff(prefix)
    header = dict(schema="daedalus.bayonet_wall_second_mark.v1", prefix_sha256=SHA,
                  task_source_sha256=mark.TASK_SHA, task_sha256=prefix["task_sha256"],
                  policy_sha256=prefix["policy_sha256"], identity=prefix["identity"], limits=prefix["limits"])
    if initial is None:
        return dict(header, start=None, request=None, second_mark=dict(status="blocked", run=None),
                    placement_release=None, posture_transition=None, contact=None)
    start = prefix["handoff"]
    goals = registered["task"]["goals_m"]
    identity = prefix["identity"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40,80,4.))
    spec, _, matched, trained, face = task.focus.gasket.sealed_inputs()
    drive = registered["task"]["cases"][identity["drive"]]["identity"]
    if (prefix["task_sha256"] != source.digest(goals) or prefix["request"]["goal_xyz"] != goals[0]
            or source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"]
            or identity["inertia_kg_m2"] != drive["inertia_kg_m2"]
            or spec["policy_sha256"] != drive["policy_sha256"] or prefix["policy_sha256"] != drive["policy_sha256"]
            or prefix["limits"] != dict(registered["limits"],torque_cap_nm=3.5)):
        raise ValueError("Changed design, task, policy or limits")
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    known = [{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if task.axis.edge.coordinates(g)]
    prior = [pin(task.development.collar.experiment.ARCHIVE,task.development.collar.RESULT_SHA),
             pin(task.focus.ARCHIVE,task.history.FOCUS_SHA),
             pin(task.focus.gasket.ARCHIVE,task.focus.pooled.gasket.RESULT_SHA)]
    bank = task.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*prior])
    if source.digest(bank) != registered["exclusions_sha256"]:
        raise ValueError("Changed exclusion bank")
    goal = goals[1]
    tool = forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
    request = dict(tool_xyz=tool,goal_xyz=goal)
    try:
        task.axis.edge.reject_overlap(goal,tool,bank)
        spacing = task.cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
    except ValueError as exc:
        result = dict(status="excluded",reason=str(exc),decision=None,ik=None,run=None)
    else:
        decision = task.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
            docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
        decision = task.axis.learned.infer(decision,docs[task.axis.learned.ARCHIVE.name]["model"],tool,goal)
        extended = task.axis.learned.infer(decision,docs[task.axis.ARCHIVE.name]["model"],tool,goal)
        if extended is not decision and extended["command_m"] is not None:
            extended = dict(extended,branch="axis_augmented_linear")
        decision = task.cube.extend(extended,trained["model"],tool,goal)
        measure = prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        result = task.rail.edge.execute(arm,start,goal,decision,measure,identity["inertia_kg_m2"],prefix["limits"])
        result["training_separation"] = spacing
    run = result["run"]
    next_state = None
    if run is not None:
        if (source.digest(run["trace"]) != run["trace_sha256"]
                or prep.baseline.parity.state(run["trace"][0]) != start):
            raise ValueError("Invalid achieved replay start or trace")
        if result["status"] == "passed":
            if run["trace"][-1]["tick"] != 16 or not all(run["checks"].values()):
                raise ValueError("Invalid second mark handoff")
            next_state = prep.baseline.parity.state(run["trace"][-1])
    return dict(header, first_mark_trace_sha256=initial["run"]["trace_sha256"],
                start=start, start_sha256=source.digest(start), start_s=6., deadline_s=6.5,
                request=request, second_mark=result, placement_release=next_state,
                posture_transition=None, contact=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
