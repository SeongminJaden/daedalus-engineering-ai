"""Matched frozen-policy kinematic transfer after an authored 20 mm axial TCP extension."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_clone_increment_transfer as prior

SOURCE = ("embodiment-clone-increment-transfer-v1.json", "ef9ec93b031c27708d8d352b0e362a6c1f6f637ac00384ad633ef0acd6c08254")
EXTENSION_M = .020


def rollout(actual, calibration, pair, protocol):
    q = pair["steps"][0]["increment"]["q_before_rad"]
    steps = []
    for old in pair["steps"]:
        measured = forward_kinematics(calibration,q).tool_position().tolist()
        actual_before = forward_kinematics(actual,q).tool_position().tolist()
        goal = old["request"]["goal_xyz"]
        req = prior.clone.make_request(measured,goal)
        res = prior.clone.infer(req)
        motion = prior.joint_step.step(calibration,q,res["tool_delta_xyz_m"],contract=protocol["contract"]["protocol"]["action"],
                                       damping_m_per_rad=protocol["damping_m_per_rad"],step_limit_rad=protocol["step_limit_rad"])
        q = motion["q_after_rad"]
        achieved = forward_kinematics(actual,q).tool_position().tolist()
        err = math.dist(goal,achieved)
        steps.append(dict(site=old["site"],request=req,response=res,increment=motion,actual_before_m=actual_before,
                          achieved_m=achieved,observation_error_m=math.dist(measured,actual_before),
                          actual_goal_error_m=err,within_1mm=err<=protocol["site_tolerance_m"],
                          original_goal_error_m=old["goal_error_m"]))
    return steps


def study():
    src=prior.load(*SOURCE)
    bc=prior.clone.bc
    if src["contract"]!=prior.clone.contract() or src["split"]!="development":
        raise ValueError("Frozen protocol or split mismatch")
    pairs=[]
    for pair in src["pairs"]:
        base=bc._changed_forearm_length(bc.build_arm(),pair["forearm_change_m"])
        if bc._digest(base.model_dump(mode="json"))!=pair["design_sha256"]:
            raise ValueError("Parent design mismatch")
        actual=base.model_copy(deep=True)
        actual.tool_offset_m+=EXTENSION_M
        replacement=bc._digest(actual.model_dump(mode="json"))
        row=dict(task_id=pair["task_id"],source_pair_id=pair["pair_id"],origin_m=pair["origin_m"],
                 forearm_change_m=pair["forearm_change_m"],parent_design_sha256=pair["design_sha256"],
                 extended_design_sha256=replacement,start_pass=pair["start_pass"],cases=[])
        pairs.append(row)
        if not pair["start_pass"]:
            continue
        for label,model,sha in (("stale",base,pair["design_sha256"]),("corrected",actual,replacement)):
            steps=rollout(actual,model,pair,src)
            if label=="stale" and any(new[k]!=old[k] for new,old in zip(steps,pair["steps"],strict=True)
                                      for k in ("request","response","increment")):
                raise ValueError("Nominal command sequence does not reproduce archived policy")
            row["cases"].append(dict(calibration=label,controller_design_sha256=sha,steps=steps))
    return dict(schema="daedalus.clone_tcp_calibration.v1",source_sha256=SOURCE[1],split=src["split"],family=src["family"],
                extension_local_x_m=EXTENSION_M,contract=src["contract"],damping_m_per_rad=src["damping_m_per_rad"],
                step_limit_rad=src["step_limit_rad"],goal_tolerance_m=src["site_tolerance_m"],pairs=pairs,
                scope="Authored change of tool control point only; no new solid or mass. Both calibrations start from "
                      "the original joint pose; the actual extended TCP starts 20 mm away from the old TCP. "
                      "Correction updates encoder-FK observation and joint-step Jacobian together. Ideal joint "
                      "increments, no dynamics, external position sensor, fit, orientation control or timing.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
