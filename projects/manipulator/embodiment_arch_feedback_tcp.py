"""Compare stale and corrected TCP feedback at the registered synthetic arch targets."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_arch_fixed_tcp as fixed
from .embodiment_cartesian_action_step import step

PARENT = ("embodiment-arch-fixed-tcp-v1.json",
          "eede2d1e311274bc705d243830060555ecfc5b690e62c4bc515a78aabc104729")


def feedback(actual, model, goals, seed, protocol):
    """Only targets and the carried joint state can affect each fresh inference."""
    q = seed
    rows = []
    for goal in goals:
        observed = forward_kinematics(model, q).tool_position().tolist()
        before = forward_kinematics(actual, q).tool_position().tolist()
        request = fixed.clone.make_request(observed, goal)
        response = fixed.clone.infer(request)
        increment = step(model, q, response["tool_delta_xyz_m"],
                         contract=protocol["contract"]["protocol"]["action"],
                         damping_m_per_rad=protocol["damping_m_per_rad"],
                         step_limit_rad=protocol["step_limit_rad"])
        q = increment["q_after_rad"]
        actual_xyz = forward_kinematics(actual, q).tool_position().tolist()
        error = math.dist(actual_xyz, goal)
        rows.append(dict(request=request, response=response, increment=increment, actual_before_m=before,
                         actual_after_m=actual_xyz, goal_error_m=error,
                         unchanged_joint_state=q == increment["q_before_rad"],
                         within_goal_tolerance=error <= protocol["goal_tolerance_m"]))
    return rows


def study():
    parent = fixed.load(*PARENT)
    protocol = fixed.load(*fixed.CALIBRATION)
    source = fixed.load(fixed.starts.BASELINE, fixed.starts.BASE_SHA)
    training = fixed.load(fixed.bc.TRAIN, fixed.TRAIN_SHA)
    if parent["contract"] != fixed.clone.contract() or parent["contract"] != protocol["contract"]:
        raise ValueError("Frozen policy contract differs")
    controls = {r["pair_id"]: r for r in parent["rows"]}
    rows = []
    for row in fixed.heldout_rows(source, training):
        control = controls.pop(row["pair_id"])
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
        actual = arm.model_copy(deep=True)
        actual.tool_offset_m += protocol["extension_local_x_m"]
        if (control["task"] != row["task"] or control["design_sha256"] != fixed.bc._digest(arm.model_dump(mode="json"))
                or control["actual_design_sha256"] != fixed.bc._digest(actual.model_dump(mode="json"))
                or parent["seed_rad"] != source["initial_joint_rad"]):
            raise ValueError("Task, design or starting state differs")
        cases = {}
        for label, model in (("stale", arm), ("corrected", actual)):
            sites = feedback(actual, model, row["task"]["xyz_m"], parent["seed_rad"], protocol)
            cases[label] = dict(sites=sites, passes=sum(s["within_goal_tolerance"] for s in sites),
                                fixed_setpoint_errors_m=[s["cases"][label]["goal_error_m"] for s in control["sites"]])
        rows.append(dict(task=row["task"], pair_id=row["pair_id"], design_sha256=control["design_sha256"],
                         actual_design_sha256=control["actual_design_sha256"], forearm_change_m=row["forearm_change_m"],
                         cases=cases))
    if controls:
        raise ValueError("Unmatched fixed-setpoint control")
    return dict(schema="daedalus.arch_feedback_tcp.v1", parent_sha256=PARENT[1],
                development_protocol_sha256=fixed.CALIBRATION[1], evaluation_sha256=fixed.starts.BASE_SHA,
                training_file_sha256=fixed.TRAIN_SHA, contract=parent["contract"], seed_rad=parent["seed_rad"],
                damping_m_per_rad=protocol["damping_m_per_rad"], step_limit_rad=protocol["step_limit_rad"],
                extension_local_x_m=protocol["extension_local_x_m"], goal_tolerance_m=protocol["goal_tolerance_m"],
                rows=rows, scope="One policy call and one bounded position-Jacobian increment per target, "
                "including approach from the original seed. Both calibrations use ideal joint readback. "
                "Fixed-setpoint comparison used iterative IK. Previously evaluated synthetic held-out family; "
                "no timing, new fitting, measured tracking, collision or load model.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
