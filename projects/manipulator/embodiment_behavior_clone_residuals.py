"""Decompose development endpoint residuals and export timestamped joint knots."""
import json
import math
import numpy as np

from . import embodiment_behavior_clone_starts as starts

bc = starts.bc
SOURCE = "embodiment-behavior-clone-starts-v1.json"
SOURCE_SHA = "80715dbfaf014bb5f1b966bb9103a9fcdd69047f14650b0d4276d23f2dc4f724"


def trajectory(arm, task, row, policy, weights):
    knots, moves = [], []
    old = row["policies"][policy]
    if row["start_pass"]:
        initial = row["start_screen"]["retarget_q_rad"]
        knots.append(dict(time_s=0., q_rad=initial))
        def record(i, tool, goal, action, q, achieved):
            command = tool + action
            prediction = command - goal
            ik = achieved - command
            total = achieved - goal
            knots.append(dict(time_s=i*bc.DT, q_rad=list(q)))
            moves.append(dict(time_s=i*bc.DT, tool_before_m=tool.tolist(), goal_m=goal,
                              command_m=command.tolist(), achieved_m=achieved.tolist(),
                              prediction_error_m=prediction.tolist(), ik_residual_m=ik.tolist(),
                              goal_error_m=total.tolist(), closure_error_m=float(np.linalg.norm(prediction+ik-total))))
        replay = bc.episode(arm,task,weights,initial_q=initial,first_site=1,observe=record)
        if replay != old["matched_transitions"]:
            raise ValueError("Replay differs from matched development archive")
        for move, sample in zip(moves, replay["samples"], strict=True):
            move["passes"] = sample["passes"]
            move["ik_status"] = sample["ik_status"]
    elif old["matched_transitions"] is not None or old["success"]:
        raise ValueError("Inconsistent archived start failure")
    return dict(policy=policy, passes=old["success"], start_pass=row["start_pass"], moves=moves, knots=knots,
                trajectory_sha256=bc._digest([row["design_sha256"],task["task_id"],policy,knots]))


def study():
    source = starts.load(SOURCE,SOURCE_SHA)
    checkpoint = json.loads((bc.ROOT / bc.CHECKPOINT).read_text())
    bc.verify(checkpoint)
    if source["checkpoint_sha256"] != checkpoint["content_sha256"] or checkpoint["content_sha256"] != bc.CHECKPOINT_SHA:
        raise ValueError("Frozen checkpoint mismatch")
    weights = dict(teacher=np.eye(3)*bc.teacher()["gain"], learned=checkpoint["weights"])
    tasks = {t["task_id"]:t for t in bc.tasks("development")}
    pairs = []
    for row in source["rows"]:
        task = tasks[row["task_id"]]
        arm = bc._changed_forearm_length(bc.build_arm(),row["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != row["design_sha256"] or task["xyz_m"] != row["goals_base_m"]:
            raise ValueError("Geometry or goals differ from archived pair")
        policies = {key:trajectory(arm,task,row,key,w) for key,w in weights.items()}
        pairs.append(dict(task_id=task["task_id"], pair_id=row["pair_id"], design_sha256=row["design_sha256"],
                          forearm_change_m=row["forearm_change_m"], joint_names=[j.name for j in arm.actuated_joints()],
                          policies=policies))
    summary = {}
    for key in weights:
        moves = [m for p in pairs for m in p["policies"][key]["moves"]]
        summary[key] = dict(move_count=len(moves), failed_moves=sum(not m["passes"] for m in moves),
                            rms_um={field.removesuffix("_m"):1e6*math.sqrt(sum(math.hypot(*m[field])**2 for m in moves)/len(moves))
                                    for field in ("prediction_error_m","ik_residual_m","goal_error_m")} if moves else {})
    return bc.seal(dict(schema="daedalus.bc_residuals.v1", source_file_sha256=SOURCE_SHA,
                        checkpoint_sha256=bc.CHECKPOINT_SHA, teacher_sha256=bc.TEACHER_HASH,
                        family=source["family"], split="development", frame="arm_base", pairs=pairs, summary=summary,
                        convention="Signed XYZ vectors in metres: command minus goal plus achieved minus command "
                        "equals achieved minus goal. RMS is the root mean squared Euclidean norm over reached moves.",
                        scope="Position-only kinematic knots. No interpolation, endpoint velocities, accelerations, "
                        "or dynamic torque profile prescribed. Static feasibility is inherited from the replay."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
