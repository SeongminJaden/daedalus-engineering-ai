"""Evaluate the first frozen Cartesian policy request on the completed synthetic shelf route."""
import json

from core.assembly import forward_kinematics
from . import embodiment_demo_clone_gate as gate
from . import embodiment_site_fold_shelf_handoff as handoff
from . import embodiment_shelf_third_retime as completion

COMPLETION_SHA = "1706d1cf1c7904dd1380466c338d83fd3373ebfedd5c74272f45ae2665bde241"
ARCHIVE = completion.ARCHIVE.with_name("embodiment-shelf-clone-entry-v1.json")


def audit():
    short = handoff.first.timing.prior.via.direct.postures.sites.short
    pin = short.loaded.replay.DYNAMICS.paired.bundle.pinned
    first = pin(handoff.SOURCE, handoff.SHA)
    route = pin(completion.ARCHIVE, COMPLETION_SHA)
    registry = pin(handoff.first.TASK_FILE, handoff.first.TASK_SHA)
    task, = [t for t in registry["records"] if t["record_id"] == first["source_record_id"]]
    training = pin(gate.data / gate.adapter.bc.TRAIN, gate.prior.TRAIN_FILE_SHA)
    gate.adapter.bc.verify(training)
    train_families = sorted({episode["task"]["family"] for episode in training["episodes"]})
    arm, *_ = short.sources()
    design = short.loaded.digest(arm.model_dump(mode="json"))
    fold, = [r for r in first["runs"] if r["name"] == "fold"]
    start = first["start_q_rad"]
    goals = route["goals_m"]
    if (not route["sequence_pass"] or not fold["passes"] or task["split"] != "held_out"
            or task["task"] in train_families or any(e["task"]["split"] != "train" for e in training["episodes"])
            or any(first[k] != route[k] for k in ("source_task_id", "source_record_id", "task", "split"))
            or route["source_task_id"] != task["task_id"] or route["task"] != task["task"]
            or goals != task["target_base_m"] or goals[0] != first["goal_m"]
            or start != fold["knots"][0] or start != fold["run"]["trace"][0]["q_rad"]
            or design != route["design_sha256"] or design != first["design_sha256"]):
        raise ValueError("Shelf task, reference, split or design mismatch")

    tool = forward_kinematics(arm, start).tool_position().tolist()
    request = gate.adapter.make_request(tool, goals[0])
    decision = gate.gated_infer(request)
    # No transition rule executes an emitted command in this entry audit.
    blocked = decision["clone_response"] is None
    return dict(schema="daedalus.shelf_clone_entry.v1", task=task["task"], split=task["split"],
                source_record_id=task["record_id"], source_task_id=task["task_id"], design_sha256=design,
                sources={handoff.SOURCE.name:handoff.SHA, completion.ARCHIVE.name:COMPLETION_SHA,
                         handoff.first.TASK_FILE.name:handoff.first.TASK_SHA,
                         gate.adapter.bc.TRAIN:gate.prior.TRAIN_FILE_SHA,
                         gate.adapter.bc.CHECKPOINT:gate.adapter.CHECKPOINT_FILE_SHA},
                contract=gate.adapter.contract(), training_families=train_families,
                entry=dict(q_rad=start, request=request, decision=decision),
                remaining_sites=[dict(site_index=i, goal_m=goal, request=None, response=None,
                                      status="blocked_by_entry_abstention" if blocked else "outside_entry_audit")
                                 for i,goal in enumerate(goals[1:],1)],
                authored_reference=dict(goals_m=goals, deadlines_s=route["absolute_deadlines_s"],
                                        achieved_error_m=route["prior_checkpoint_errors_m"]+[route["metrics"]["error_m"]],
                                        first_fold_reference_sha256=fold["reference_sha256"],
                                        first_ik_target_fk_m=forward_kinematics(arm,fold["knots"][-1]).tool_position().tolist()),
                policy_route_error_m=None, policy_execution=None)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
