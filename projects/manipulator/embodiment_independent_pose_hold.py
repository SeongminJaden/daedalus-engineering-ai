"""Independent full-pose IK at existing point queries under one shared tool orientation."""
import json
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_independent_point_design as design
from . import embodiment_pose as pose


def study():
    src = design.prior.load(*design.SOURCE)
    bc = design.prior.clone.bc
    nominal = bc.build_arm()
    ref, = [r for r in src["rows"] if r["forearm_change_m"]==0. and r["goal_m"]==[.453,.182,.025]]
    if ref["design_sha256"] != bc._digest(nominal.model_dump(mode="json")):
        raise ValueError("Orientation reference design mismatch")
    rotation = forward_kinematics(nominal,ref["seed_q_rad"]).tool[:3,:3]
    rows = []
    for r in src["rows"]:
        arm = bc._changed_forearm_length(nominal,r["forearm_change_m"])
        if r["design_sha256"]!=bc._digest(arm.model_dump(mode="json")) or r["target_id"]!=bc._digest(["arm_base","m",r["goal_m"]]):
            raise ValueError("Source design or point mismatch")
        old = r["direct_ik"]
        row = dict(position_target_id=r["target_id"],pose_target_id=bc._digest([r["target_id"],rotation.tolist()]),
                   goal_m=r["goal_m"],design_sha256=r["design_sha256"],forearm_change_m=r["forearm_change_m"],
                   position_control_status=old["position_status"],full_pose=None,position_control_orientation_error_rad=None)
        rows.append(row)
        if old["position_status"]=="outside_reach_bound":
            row["status"]="outside_position_reach_bound"
            continue
        if old["position_status"]=="reached":
            achieved = forward_kinematics(arm,old["retarget_q_rad"]).tool[:3,:3]
            row["position_control_orientation_error_rad"] = float(Rotation.from_matrix(rotation@achieved.T).magnitude())
        solved = pose.solve(arm,r["goal_m"],rotation)
        row["full_pose"] = {k:solved[k] for k in ("q_rad","position_error_m","orientation_error_rad",
                                                  "within_joint_limits","nfev","solved")}
        row["status"] = "solved" if solved["solved"] else "unsolved"
    return dict(schema="daedalus.independent_pose_hold.v1",source_file_sha256=design.SOURCE[1],
                source_dataset_sha256=src["dataset_sha256"],checkpoint_lineage_sha256=src["contract"]["checkpoint_sha256"],
                orientation_base=rotation.tolist(),orientation_source_start_pair_id=ref["start_pair_id"],
                orientation_source_q_rad=ref["seed_q_rad"],full_pose_solver_seed_rad=list(pose.SEED),
                position_tolerance_m=pose.POS_TOL,orientation_tolerance_rad=pose.ANG_TOL,rows=rows,
                scope="Authored orientation constraint fixed to the nominal arm's archived Cartesian-start tool frame. "
                      "Independent static IK queries, common solver seed. Position-only controls retain their archived "
                      "design-specific seeds. No orientation inference from the position-only clone or timed tracking.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
