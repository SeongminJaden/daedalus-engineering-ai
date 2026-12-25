"""Replay the first bayonet mark from the achieved four-second commissioning plus hold."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_wall_commission_retime as prep
from . import embodiment_bayonet_socket_transfer as task

source = task.source
PREFIX_SHA = "2f5b651d96134f0699d98c305651a961981ab00e237a6c2a9afa956a5d4bb0a9"
TASK_SHA = prep.baseline.parity.task.SHA
ARCHIVE = prep.ARCHIVE.with_name("embodiment-bayonet-wall-first-mark-v1.json")


def checked_release(prefix):
    motion, hold = prefix["movement"], prefix["hold"]
    if (prefix["failed_movement_gates"] or hold is None or not all(hold["checks"].values())
            or not all(motion["checks"][g] for g in prep.commission.MOTION_GATES)):
        raise ValueError("Unqualified commissioning handoff")
    state = prep.baseline.parity.state
    if (motion["ticks"] != 128 or hold["ticks"] != 16
            or any(source.digest(r["trace"]) != r["trace_sha256"] for r in (motion, hold))
            or state(motion["trace"][-1]) != state(hold["trace"][0])
            or state(hold["trace"][-1]) != prefix["release"]):
        raise ValueError("Discontinuous commissioning release")
    return prefix["release"]


def audit():
    pin = source.radial.previous.pinned
    prefix = pin(prep.ARCHIVE, PREFIX_SHA)
    registered = pin(task.ARCHIVE, TASK_SHA)
    start = checked_release(prefix)
    goals = registered["task"]["goals_m"]
    identity = prefix["identity"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40,80,4.))
    spec, _, matched, trained, face = task.focus.gasket.sealed_inputs()
    drive = registered["task"]["cases"][identity["drive"]]["identity"]
    if (prefix["task_sha256"] != source.digest(goals) or prefix["goals_m"] != goals
            or source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"]
            or identity["inertia_kg_m2"] != drive["inertia_kg_m2"]
            or spec["policy_sha256"] != drive["policy_sha256"]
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
    goal = goals[0]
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
                raise ValueError("Invalid first mark handoff")
            next_state = prep.baseline.parity.state(run["trace"][-1])
    return dict(schema="daedalus.bayonet_wall_first_mark.v1",prefix_sha256=PREFIX_SHA,task_source_sha256=TASK_SHA,
                task_sha256=prefix["task_sha256"],policy_sha256=drive["policy_sha256"],identity=identity,
                limits=prefix["limits"],hold_trace_sha256=prefix["hold"]["trace_sha256"],start=start,
                start_sha256=source.digest(start),start_s=4.5,deadline_s=5.,request=request,first_mark=result,
                next_state=next_state,second_mark=dict(goal_m=goals[1],status="unassessed" if next_state else "blocked",run=None),
                contact=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
