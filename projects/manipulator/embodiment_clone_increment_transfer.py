"""Sequential frozen-clone inference through one bounded joint increment per development waypoint."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_cartesian_action_step as joint_step
from . import embodiment_frozen_clone_adapter as clone
from .embodiment_transfer_fixture import load

STARTS = ("embodiment-behavior-clone-starts-v1.json", "80715dbfaf014bb5f1b966bb9103a9fcdd69047f14650b0d4276d23f2dc4f724")


def study():
    starts = load(*STARTS)
    spec = clone.contract()
    bc = clone.bc
    if starts["checkpoint_sha256"] != spec["checkpoint_sha256"]:
        raise ValueError("Archived reference checkpoint mismatch")
    by_pair = {(r["task_id"], r["forearm_change_m"]): r for r in starts["rows"]}
    results = []
    for task in bc.tasks("development"):
        for length_change in (-.02, 0.):
            source = by_pair.pop((task["task_id"], length_change))
            arm = bc._changed_forearm_length(bc.build_arm(), length_change)
            design = bc._digest(arm.model_dump(mode="json"))
            if design != source["design_sha256"] or task["xyz_m"] != source["goals_base_m"]:
                raise ValueError("Frozen design or route mismatch")
            result = dict(design_sha256=design, task_id=task["task_id"], pair_id=source["pair_id"],
                          forearm_change_m=length_change, origin_m=task["xyz_m"][0],
                          start_pass=source["start_pass"], steps=[])
            results.append(result)
            if not source["start_pass"]:
                continue
            q = source["start_screen"]["retarget_q_rad"]
            start = forward_kinematics(arm, q).tool_position().tolist()
            if start != source["start_base_m"] or math.dist(start, task["xyz_m"][0]) > starts["start_tolerance_m"]:
                raise ValueError("Archived Cartesian start mismatch")
            for i, goal in enumerate(task["xyz_m"][1:], 1):
                observed = forward_kinematics(arm, q).tool_position().tolist()
                request = clone.make_request(observed, goal)
                response = clone.infer(request)
                motion = joint_step.step(arm, q, response["tool_delta_xyz_m"], contract=spec["protocol"]["action"],
                                         damping_m_per_rad=.01, step_limit_rad=.2)
                q = motion["q_after_rad"]
                achieved = forward_kinematics(arm, q).tool_position().tolist()
                error = math.dist(achieved, goal)
                original = source["policies"]["learned"]["matched_transitions"]["samples"][i-1]
                if i == 1 and math.dist(original["action_m"], response["tool_delta_xyz_m"]) > 1e-14:
                    raise ValueError("First frozen inference differs from archived matched-start control")
                result["steps"].append(dict(site=i, request=request, response=response,
                                            response_sha256=bc._digest(response), increment=motion,
                                            achieved_m=achieved, goal_error_m=error, within_1mm=error <= .001,
                                            archived_iterative_ik_goal_error_m=original["goal_error_m"]))
    if by_pair:
        raise ValueError("Unexpected source design/task pairs")
    return dict(schema="daedalus.clone_increment_transfer.v1", starts_file_sha256=STARTS[1], contract=spec,
                split="development", family=starts["family"], damping_m_per_rad=.01, step_limit_rad=.2,
                site_tolerance_m=.001, pairs=results,
                scope="Three sequential position-only increments from matched starts at two translations of one "
                      "synthetic development family. Clone observes achieved FK at every site. No clock or dynamics.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
