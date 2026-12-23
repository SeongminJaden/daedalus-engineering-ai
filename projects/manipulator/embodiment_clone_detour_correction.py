"""Stop a frozen-clone position correction at the first 1 mm hit or four kinematic updates."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_clone_increment_transfer as prior

SOURCE = ("embodiment-clone-waypoint-detour-v1.json", "cdd5ae788c9ae319af6fe4bc8b1227de4e5b067215f074af2aeffd308c784720")
TOL_M = .001
BUDGET = 4


def correct(arm, initial_q, goal, contract, damping, step_cap):
    q = list(initial_q)
    xyz = forward_kinematics(arm, q).tool_position().tolist()
    prior.clone.xyz(goal)
    initial_error = error = math.dist(xyz, goal)
    history = []
    while error > TOL_M and len(history) < BUDGET:
        req = prior.clone.make_request(xyz, goal)
        response = prior.clone.infer(req)
        step = prior.joint_step.step(arm, q, response["tool_delta_xyz_m"], contract=contract,
                                     damping_m_per_rad=damping, step_limit_rad=step_cap)
        q = step["q_after_rad"]
        xyz = forward_kinematics(arm, q).tool_position().tolist()
        error = math.dist(xyz, goal)
        history.append(dict(request=req, response=response, increment=step, achieved_m=xyz, goal_error_m=error))
    return dict(initial_q_rad=list(initial_q), goal_m=goal, initial_error_m=initial_error, final_error_m=error,
                status="within_tolerance" if error <= TOL_M else "budget_exhausted", updates=history)


def study():
    detour = prior.load(*SOURCE)
    from .embodiment_clone_waypoint_detour import SOURCE as original_source
    original = prior.load(*original_source)
    if (detour["source_sha256"] != original_source[1] or original["contract"] != detour["contract"]
            or detour["contract"] != prior.clone.contract() or detour["site_tolerance_m"] != TOL_M):
        raise ValueError("Detour source, checkpoint or tolerance mismatch")
    rows = []
    for pair in detour["pairs"]:
        out = dict(source_pair_id=pair["source_pair_id"], source_status=pair["status"], correction=None)
        rows.append(out)
        if pair["status"] != "evaluated":
            continue
        arm = prior.clone.bc._changed_forearm_length(prior.clone.bc.build_arm(), pair["forearm_change_m"])
        if prior.clone.bc._digest(arm.model_dump(mode="json")) != pair["design_sha256"]:
            raise ValueError("Design mismatch")
        middle, final = pair["steps"]
        run = correct(arm, middle["increment"]["q_after_rad"], final["request"]["goal_xyz"],
                      detour["contract"]["protocol"]["action"], original["damping_m_per_rad"], original["step_limit_rad"])
        if run["updates"] and any(run["updates"][0][k] != final[k] for k in run["updates"][0]):
            raise ValueError("Recomputed first correction differs from frozen one-step control")
        out.update(design_sha256=pair["design_sha256"], task_id=pair["task_id"], origin_m=pair["origin_m"],
                   forearm_change_m=pair["forearm_change_m"], archived_final_error_m=final["goal_error_m"], correction=run)
    return dict(schema="daedalus.clone_detour_correction.v1", detour_sha256=SOURCE[1], original_sha256=original_source[1],
                contract=detour["contract"], family=detour["family"], split=detour["split"], tolerance_m=TOL_M,
                max_updates=BUDGET, pairs=rows, scope="Position feedback on achieved FK only; no timing, dynamics or collision model.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
