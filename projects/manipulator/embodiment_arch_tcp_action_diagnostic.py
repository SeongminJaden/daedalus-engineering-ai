"""Diagnose one-step misses from each archived corrected-TCP pre-command state."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_feedback_tcp as parent

SOURCE = ("embodiment-arch-feedback-tcp-v1.json",
          "b5cab42f8ff6072e4594a692f7935dfa51c5dbcce196da2a88fba857d080e644")
MAX_STEPS = 12


def diagnose(arm, old, spec):
    goal = old["request"]["goal_xyz"]
    seed = old["increment"]["q_before_rad"]
    cases = {}
    for mode in ("fixed_first_setpoint", "fresh_inference", "exact_displacement_once"):
        q = seed
        updates = []
        for index in range(1 if mode == "exact_displacement_once" else MAX_STEPS):
            xyz = forward_kinematics(arm, q).tool_position().tolist()
            response = None
            if mode == "exact_displacement_once":
                action = np.subtract(goal, xyz)
            elif mode == "fresh_inference" or index == 0:
                response = parent.fixed.clone.infer(parent.fixed.clone.make_request(xyz, goal))
                if index == 0 and response != old["response"]:
                    raise ValueError("First inference differs from archive")
                target = response["command_target_xyz_m"]
                action = response["tool_delta_xyz_m"]
            else:
                action = np.subtract(target, xyz)
            inc = parent.step(arm, q, action, contract=spec["contract"]["protocol"]["action"],
                              damping_m_per_rad=spec["damping_m_per_rad"], step_limit_rad=spec["step_limit_rad"])
            if index == 0 and mode != "exact_displacement_once" and inc != old["increment"]:
                raise ValueError("First joint update differs from archive")
            q = inc["q_after_rad"]
            achieved = forward_kinematics(arm, q).tool_position().tolist()
            err = math.dist(achieved, goal)
            updates.append(dict(q_after_rad=q, action_m=list(action), response=response, achieved_m=achieved,
                                joint_step_norm_rad=math.dist(inc["q_before_rad"], q), hit_limits=inc["hit_joint_limits"],
                                error_m=err))
            if err <= spec["goal_tolerance_m"]:
                break
        cases[mode] = dict(updates=updates, passed=err <= spec["goal_tolerance_m"])
    required = np.subtract(goal, old["actual_before_m"])
    action = np.array(old["response"]["tool_delta_xyz_m"])
    if np.linalg.norm(required) == 0 or np.linalg.norm(action) == 0:
        angle = None
    else:
        angle = math.degrees(math.atan2(np.linalg.norm(np.cross(action, required)), np.dot(action, required)))
    return dict(goal_m=goal, q_before_rad=seed, archived_error_m=old["goal_error_m"], direction_angle_deg=angle,
                action_to_required_norm_ratio=float(np.linalg.norm(action)/np.linalg.norm(required)) if any(required) else None,
                commanded_setpoint_goal_distance_m=math.dist(old["response"]["command_target_xyz_m"], goal), cases=cases)


def study():
    source = parent.fixed.load(*SOURCE)
    bc = parent.fixed.bc
    if source["contract"] != parent.fixed.clone.contract():
        raise ValueError("Checkpoint or contract differs")
    rows = []
    for row in source["rows"]:
        arm = bc._changed_forearm_length(bc.build_arm(), row["forearm_change_m"])
        arm.tool_offset_m += source["extension_local_x_m"]
        if bc._digest(arm.model_dump(mode="json")) != row["actual_design_sha256"] or row["task"]["split"] != "held_out":
            raise ValueError("Arm or split differs")
        sites = [diagnose(arm, site, source) for site in row["cases"]["corrected"]["sites"]]
        rows.append(dict(pair_id=row["pair_id"], task=row["task"], design_sha256=row["actual_design_sha256"], sites=sites))
    return dict(schema="daedalus.arch_tcp_action_diagnostic.v1", source_file_sha256=SOURCE[1],
                contract_sha256=bc._digest(source["contract"]), max_steps=MAX_STEPS, rows=rows,
                goal_tolerance_m=source["goal_tolerance_m"], damping_m_per_rad=source["damping_m_per_rad"],
                step_limit_joint_vector_norm_rad=source["step_limit_rad"],
                scope="Independent corrective trials from each archived failed site's pre-command joints, all with "
                      "correct TCP calibration. Fixed-setpoint and fresh-inference trials stop on goal tolerance "
                      "or budget. These are local counterfactuals, without sequential route timing, contact or dynamics.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
