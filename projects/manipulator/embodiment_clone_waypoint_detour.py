"""Retarget only the middle waypoint of a three-action frozen clone sequence."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_clone_increment_transfer as prior

SOURCE = ("embodiment-clone-increment-transfer-v1.json",
          "ef9ec93b031c27708d8d352b0e362a6c1f6f637ac00384ad633ef0acd6c08254")
OFFSET_M = (0., 0., .020)


def study():
    baseline = prior.load(*SOURCE)
    clone = prior.clone
    if baseline["contract"] != clone.contract() or baseline["split"] != "development":
        raise ValueError("Baseline checkpoint, protocol or split mismatch")
    results = []
    for pair in baseline["pairs"]:
        arm = clone.bc._changed_forearm_length(clone.bc.build_arm(), pair["forearm_change_m"])
        if clone.bc._digest(arm.model_dump(mode="json")) != pair["design_sha256"]:
            raise ValueError("Design mismatch")
        if not pair["start_pass"]:
            results.append(dict(source_pair_id=pair["pair_id"], status="unassessed_start", steps=[]))
            continue
        prefix, middle, final = pair["steps"]
        goals = [[x+offset for x,offset in zip(middle["request"]["goal_xyz"], OFFSET_M)],
                 final["request"]["goal_xyz"]]
        task_id = clone.bc._digest([pair["task_id"], 2, OFFSET_M, goals])
        q = prefix["increment"]["q_after_rad"]
        if q != middle["increment"]["q_before_rad"]:
            raise ValueError("Archived shared prefix discontinuity")
        steps = []
        for goal, old in zip(goals, (middle, final)):
            tool = forward_kinematics(arm,q).tool_position().tolist()
            request = clone.make_request(tool, goal)
            response = clone.infer(request)
            motion = prior.joint_step.step(arm, q, response["tool_delta_xyz_m"], contract=baseline["contract"]["protocol"]["action"],
                                           damping_m_per_rad=baseline["damping_m_per_rad"], step_limit_rad=baseline["step_limit_rad"])
            # Independent reach check uses the same incoming state and never supplies the next policy state.
            ik = clone.bc.solve_position(arm, goal, q, .0001, [10.]*6, 70, 2700.)
            q = motion["q_after_rad"]
            achieved = forward_kinematics(arm,q).tool_position().tolist()
            err = math.dist(achieved,goal)
            steps.append(dict(site=old["site"], request=request, response=response, increment=motion, achieved_m=achieved,
                              goal_error_m=err, within_1mm=err<=baseline["site_tolerance_m"],
                              original_goal_m=old["request"]["goal_xyz"], original_goal_error_m=old["goal_error_m"],
                              direct_goal_ik=ik))
        results.append(dict(source_pair_id=pair["pair_id"], source_task_id=pair["task_id"], task_id=task_id,
                            design_sha256=pair["design_sha256"], forearm_change_m=pair["forearm_change_m"],
                            origin_m=pair["origin_m"], prefix_site=prefix["site"], prefix_sha256=clone.bc._digest(prefix),
                            status="evaluated", steps=steps))
    return dict(schema="daedalus.clone_waypoint_detour.v1", source_sha256=SOURCE[1], contract=baseline["contract"],
                split=baseline["split"], family=baseline["family"], edited_site=2, base_offset_m=list(OFFSET_M),
                site_tolerance_m=baseline["site_tolerance_m"], pairs=results,
                scope="Authored 20 mm base-Z perturbation of one development site. The final target is preserved. "
                      "Single kinematic increments with a separate iterative position IK diagnostic.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
