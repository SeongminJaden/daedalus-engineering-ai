"""Score the frozen clone and controller from matched development Cartesian starts."""
import json
import math

import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_behavior_clone as bc
from .embodiment_transfer_fixture import load

BASELINE = "embodiment-behavior-clone-evaluation-v1.json"
BASE_SHA = "4d93743a00d9bc6a64049b1a864b30c552030d9326f1cd3a6658a5563be43809"
START_TOL_M = 1e-9


def segment(samples):
    return dict(site_count=len(samples), success=all(s["passes"] for s in samples),
                rms_m=math.sqrt(sum(s["goal_error_m"]**2 for s in samples)/len(samples)))


def paired(arm, task, weights, old):
    if task["split"] != "development" or task["family"] not in bc.FAMILIES["development"]:
        raise ValueError("Expected a development family")
    goal = task["xyz_m"][0]
    seed_tool = forward_kinematics(arm, bc.SEED).tool_position()
    setup = bc.solve_position(arm, goal, bc.SEED, START_TOL_M, [10.]*6, 70, 2700.)
    q = setup["retarget_q_rad"]
    start = forward_kinematics(arm, q).tool_position().tolist()
    valid = setup["success"] and math.dist(start,goal) <= START_TOL_M
    row = dict(task_id=task["task_id"], pair_id=old["pair_id"], design_sha256=old["design_sha256"],
               forearm_change_m=old["forearm_change_m"], goals_base_m=task["xyz_m"],
               seed_to_start_distance_m=math.dist(seed_tool, goal), start_base_m=start,
               start_residual_m=math.dist(start,goal), start_screen=setup, start_pass=valid, policies={})
    for name, weight in weights.items():
        original = old[name]["samples"]
        if [s["time_s"] for s in original] != [i*bc.DT for i in range(len(task["xyz_m"]))]:
            raise ValueError("Archived sample clock differs")
        trial = bc.episode(arm,task,weight,initial_q=q,first_site=1) if valid else None
        row["policies"][name] = dict(original_approach=segment(original[:1]),
                                     original_transitions=segment(original[1:]), matched_transitions=trial,
                                     success=bool(valid and trial["success"]))
    return row


def study():
    checkpoint = json.loads((bc.ROOT / bc.CHECKPOINT).read_text())
    bc.verify(checkpoint)
    baseline = load(BASELINE,BASE_SHA)
    if checkpoint["content_sha256"] != bc.CHECKPOINT_SHA or baseline["checkpoint_sha256"] != bc.CHECKPOINT_SHA:
        raise ValueError("Checkpoint changed")
    weights = dict(teacher=np.eye(3)*bc.teacher()["gain"], learned=checkpoint["weights"])
    original = {r["pair_id"]:r for r in baseline["rows"] if r["task"]["split"] == "development"}
    rows = []
    for task in bc.tasks("development"):
        for delta in (0., -.02):
            arm = bc._changed_forearm_length(bc.build_arm(),delta)
            pair_id = bc._digest([task["task_id"],bc._digest(arm.model_dump(mode="json")),bc.SEED])
            old = original.pop(pair_id)
            if old["task"] != task or old["forearm_change_m"] != delta:
                raise ValueError("Archived design or task differs")
            rows.append(paired(arm,task,weights,old))
    if original:
        raise ValueError("Unmatched archived development rows")
    return bc.seal(dict(schema="daedalus.bc_matched_starts.v1", teacher_sha256=bc.TEACHER_HASH,
                        checkpoint_sha256=bc.CHECKPOINT_SHA, baseline_file_sha256=BASE_SHA,
                        start_tolerance_m=START_TOL_M, seed_joint_rad=bc.SEED, family="diagonal_sweep",
                        rows=rows, scope="Offline policy-independent position IK at the first goal. Both policies "
                        "use identical joint starts per arm, then independently track three transitions. "
                        "The original approach and original three transitions are reported separately. "
                        "Tool orientation, continuous-time dynamics and physical tracking are unassessed."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
