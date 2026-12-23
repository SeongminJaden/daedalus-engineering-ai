"""Paired joint-vector step-cap sensitivity on fixed held-out local feedback states."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_tcp_action_diagnostic as diagnostic

base = diagnostic.parent
SOURCE = ("embodiment-arch-tcp-action-diagnostic-v1.json",
          "dc309d265e58f7a26e0ffd44566a84549cd980df8a7f494ef467c6d8b0305d84")
CAPS_RAD = (.10, .20, .30)
MODES = ("fixed_first_setpoint", "fresh_inference")


def trial(arm, seed, goal, mode, cap, protocol, budget):
    if mode not in MODES or not math.isfinite(cap) or cap <= 0 or budget < 1:
        raise ValueError("Invalid mode, cap or budget")
    q = seed
    target = None
    updates = []
    for _ in range(budget):
        xyz = forward_kinematics(arm, q).tool_position().tolist()
        response = None
        if target is None or mode == "fresh_inference":
            response = base.fixed.clone.infer(base.fixed.clone.make_request(xyz, goal))
            target = response["command_target_xyz_m"]
            action = response["tool_delta_xyz_m"]
        else:
            action = np.subtract(target, xyz).tolist()
        increment = base.step(arm, q, action, contract=protocol["contract"]["protocol"]["action"],
                              damping_m_per_rad=protocol["damping_m_per_rad"], step_limit_rad=cap)
        q = increment["q_after_rad"]
        achieved = forward_kinematics(arm, q).tool_position().tolist()
        error = math.dist(achieved, goal)
        updates.append(dict(q_after_rad=q, action_m=action, response=response, achieved_m=achieved,
                            joint_step_norm_rad=math.dist(increment["q_before_rad"], q),
                            hit_limits=increment["hit_joint_limits"], error_m=error))
        if error <= protocol["goal_tolerance_m"]:
            break
    return dict(updates=updates, passed=error <= protocol["goal_tolerance_m"])


def study():
    archive = base.fixed.load(*SOURCE)
    protocol = base.fixed.load(*diagnostic.SOURCE)
    bc = base.fixed.bc
    if protocol["contract"] != base.fixed.clone.contract() or archive["source_file_sha256"] != diagnostic.SOURCE[1]:
        raise ValueError("Source or frozen checkpoint mismatch")
    rows = []
    for row, ref in zip(archive["rows"], protocol["rows"], strict=True):
        arm = bc._changed_forearm_length(bc.build_arm(), ref["forearm_change_m"])
        arm.tool_offset_m += protocol["extension_local_x_m"]
        if (row["pair_id"] != ref["pair_id"] or row["task"] != ref["task"] or row["task"]["split"] != "held_out"
                or row["design_sha256"] != bc._digest(arm.model_dump(mode="json"))):
            raise ValueError("Held-out design or route identity mismatch")
        for index, site in enumerate(row["sites"]):
            cases = []
            for cap in CAPS_RAD:
                results = {mode: trial(arm, site["q_before_rad"], site["goal_m"], mode, cap,
                                       protocol, archive["max_steps"]) for mode in MODES}
                if cap == protocol["step_limit_rad"] and any(results[m] != site["cases"][m] for m in MODES):
                    raise ValueError("Full baseline trial differs")
                cases.append(dict(cap_rad=cap, results=results))
            rows.append(dict(pair_id=row["pair_id"], task_id=row["task"]["task_id"], site=index,
                             origin_m=row["task"]["xyz_m"][0], forearm_change_m=ref["forearm_change_m"],
                             design_sha256=row["design_sha256"], seed_rad=site["q_before_rad"], goal_m=site["goal_m"],
                             cases=cases))
    return dict(schema="daedalus.arch_tcp_step_budget.v1", parent_sha256=SOURCE[1],
                protocol_source_sha256=diagnostic.SOURCE[1], contract_sha256=archive["contract_sha256"],
                caps_rad=list(CAPS_RAD), max_updates=archive["max_steps"], split="held_out", family="arch",
                damping_m_per_rad=protocol["damping_m_per_rad"], goal_tolerance_m=protocol["goal_tolerance_m"],
                rows=rows, scope="Separate local waypoint interventions on reused synthetic evaluation states. "
                "Fixed cap levels, no policy fitting, cap selection, timing, dynamics or mechanical rating.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
