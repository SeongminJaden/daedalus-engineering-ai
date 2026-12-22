"""Synthetic waypoint retargeting across changes in forearm length."""
import json
import math
from core.assembly import forward_kinematics
from .embodiment_cartesian import SEED, build_arm, solve_position, _changed_forearm_length, _digest

# Authored directly in base-frame metres, before solving either design.
FAMILIES = (
    ("panel_zigzag","development",((.42,.20,.02),(.45,.23,.04),(.48,.20,.06))),
    ("shelf_lift","held_out",((.48,.17,-.04),(.48,.22,-.04),(.51,.24,-.02))),
    ("remote_shelf","negative_control",((.45,.21,.02),(.95,.21,.02))),
)
PROTOCOL = dict(seed_rad=list(SEED),tolerance_m=.001,limits_nm=[10.]*6,iterations_per_seed=100,
                density_kg_m3=2700.,payload_kg=0.,forearm_delta_m=[-.02,.02])


def path(arm, points):
    seed = SEED
    results = []
    for point in points:
        solution = solve_position(arm,point,seed,PROTOCOL["tolerance_m"],PROTOCOL["limits_nm"],
                                  PROTOCOL["iterations_per_seed"],PROTOCOL["density_kg_m3"])
        results.append(solution)
        if solution["success"]:
            seed = solution["retarget_q_rad"]
    return results


def study():
    arm = build_arm()
    records = []
    for name,split,points in FAMILIES:
        task_id = _digest([name,split,points])
        reference = path(arm,points)
        for delta in PROTOCOL["forearm_delta_m"]:
            variant = _changed_forearm_length(arm,delta)
            design = _digest(variant.model_dump(mode="json"))
            result = path(variant,points)
            copied = [math.dist(forward_kinematics(variant,row["retarget_q_rad"]).tool_position(),point)
                      if row["success"] else None for row,point in zip(reference,points)]
            records.append(dict(task=name,split=split,task_id=task_id,target_base_m=points,design_sha256=design,
                record_id=_digest(["cartesian_path_transfer.v1",PROTOCOL,task_id,design]),forearm_delta_m=delta,
                reference=reference,copied_position_error_m=copied,retarget=result,
                copied_path_position_passes=all(e is not None and e<=PROTOCOL["tolerance_m"] for e in copied),
                retarget_path_passes=all(r["success"] for r in result)))
    archive=dict(schema="daedalus.cartesian_path_transfer.v1",protocol=PROTOCOL,
                 reference_design_sha256=_digest(arm.model_dump(mode="json")),records=records,
                 scope="Original synthetic waypoint families authored in base coordinates. Fixed solver and limits used on all splits without training or task-specific tuning. Position, travel limits and static torque at knots only. No continuous motion, orientation, collision or hardware validation.")
    return dict(archive,content_sha256=_digest(archive))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
