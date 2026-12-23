"""Replay registered arch clone setpoints after a fixed local-X TCP extension."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_starts as starts
from . import embodiment_frozen_clone_adapter as clone
from .embodiment_transfer_fixture import load

bc = clone.bc
TRAIN_SHA = "3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093"
CALIBRATION = ("embodiment-clone-tcp-calibration-v1.json",
               "563243b1b8da9894d41fa1d24547074bd7960ea4af9273d0aa2528ace02cac68")


def heldout_rows(source, training):
    registered = {t["task_id"]: t for t in bc.tasks("held_out")}
    if source["family_splits"] != {s: list(fs) for s, fs in bc.FAMILIES.items()}:
        raise ValueError("Changed family split")
    rows = [r for r in source["rows"] if r["task"]["split"] == "held_out"]
    expected = {(key, wall) for key in registered for wall in (0., -.02)}
    if len(rows) != len(expected) or {(r["task"]["task_id"], r["forearm_change_m"]) for r in rows} != expected:
        raise ValueError("Incomplete held-out pair roster")
    for row in rows:
        task = row["task"]
        if registered[task["task_id"]] != task or task["family"] != "arch":
            raise ValueError("Held-out task identity differs")
        for episode in training["episodes"]:
            train = episode["task"]
            if train["split"] != "train" or train["family"] == task["family"] or train["xyz_m"] == task["xyz_m"]:
                raise ValueError("Training and evaluation overlap or mislabeled episode")
    return rows


def replay(row, source, extension):
    arm = bc._changed_forearm_length(bc.build_arm(), row["forearm_change_m"])
    design = bc._digest(arm.model_dump(mode="json"))
    seed = source["initial_joint_rad"]
    if design != row["design_sha256"] or bc._digest([row["task"]["task_id"], design, seed]) != row["pair_id"]:
        raise ValueError("Design or seed identity differs")
    actual = arm.model_copy(deep=True)
    actual.tool_offset_m += extension
    q_old = q_new = seed
    sites = []
    for goal, archived in zip(row["task"]["xyz_m"], row["learned"]["samples"], strict=True):
        observed = forward_kinematics(arm, q_old).tool_position().tolist()
        request = clone.make_request(observed, goal)
        command = clone.infer(request)
        if command["tool_delta_xyz_m"] != archived["action_m"]:
            raise ValueError("Original action differs")
        target = command["command_target_xyz_m"]
        cases = {}
        for label, model, q in (("stale", arm, q_old), ("corrected", actual, q_new)):
            ik = bc.solve_position(model, target, q, source["ik_tolerance_m"], source["output_limits_nm"],
                                   70, source["density_kg_m3"])
            q_next = ik["retarget_q_rad"]
            achieved = forward_kinematics(actual, q_next).tool_position().tolist()
            error = math.dist(achieved, goal)
            if label == "stale":
                q_old = q_next
                nominal_error = math.dist(forward_kinematics(arm, q_old).tool_position(), goal)
                if nominal_error != archived["goal_error_m"] or ik["position_status"] != archived["ik_status"]:
                    raise ValueError("Original endpoint differs")
            else:
                q_new = q_next
            cases[label] = dict(ik=ik, achieved_xyz_m=achieved, goal_error_m=error,
                                setpoint_error_m=math.dist(achieved, target),
                                within_goal_tolerance=error <= source["goal_tolerance_m"])
        sites.append(dict(time_s=archived["time_s"], goal_xyz_m=goal, request=request, command=command,
                          archived_goal_error_m=archived["goal_error_m"], cases=cases))
    return dict(task=row["task"], pair_id=row["pair_id"], forearm_change_m=row["forearm_change_m"],
                design_sha256=design, actual_design_sha256=bc._digest(actual.model_dump(mode="json")),
                command_sequence_sha256=bc._digest([s["command"] for s in sites]), sites=sites)


def study():
    source = load(starts.BASELINE, starts.BASE_SHA)
    calibration = load(*CALIBRATION)
    train = load(bc.TRAIN, TRAIN_SHA)
    checkpoint = load(bc.CHECKPOINT, clone.CHECKPOINT_FILE_SHA)
    if (checkpoint["train_sha256"] != train["content_sha256"] or source["train_sha256"] != checkpoint["train_sha256"]
            or calibration["contract"] != clone.contract() or source["checkpoint_sha256"] != bc.CHECKPOINT_SHA):
        raise ValueError("Checkpoint or training identity differs")
    rows = [replay(r, source, calibration["extension_local_x_m"]) for r in heldout_rows(source, train)]
    return dict(schema="daedalus.arch_fixed_tcp.v1", evaluation_sha256=starts.BASE_SHA, train_file_sha256=TRAIN_SHA,
                calibration_sha256=CALIBRATION[1], contract=clone.contract(), seed_rad=source["initial_joint_rad"],
                extension_local_x_m=calibration["extension_local_x_m"], goal_tolerance_m=source["goal_tolerance_m"],
                rows=rows, scope="Previously evaluated synthetic held-out family. Replay the archived clone's original "
                "absolute setpoints with iterative IK and carried joint states. No new feedback inference on extended "
                "poses, no refit, time integration, measured TCP, added tool mass or collision assessment.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
