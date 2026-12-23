"""Carry bounded full-pose IK solutions through the three frozen independent point targets."""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_independent_point_route as route

SOURCE = ("embodiment-independent-pose-hold-v1.json","ac863e0f3c96e3b4114ae8fb5923ed5a8c53ad8de68e76597032ec36922a89bb")


def solve_seeded(arm, goal, rotation, seed):
    def residual(q):
        tcp = forward_kinematics(arm,q).tool
        return np.r_[tcp[:3,3]-goal, Rotation.from_matrix(rotation@tcp[:3,:3].T).as_rotvec()]
    joints = arm.actuated_joints()
    fit = least_squares(residual,seed,bounds=([j.lower_limit for j in joints],[j.upper_limit for j in joints]),
                        max_nfev=160,ftol=1e-12,xtol=1e-12,gtol=1e-12)
    p,w = residual(fit.x).reshape(2,3)
    return dict(seed_q_rad=list(seed), q_rad=fit.x.tolist(), nfev=fit.nfev,
                delta_q_rad=(fit.x-seed).tolist(), within_limits=arm.within_limits(fit.x,tol=0.),
                position_error_m=float(np.linalg.norm(p)),orientation_error_rad=float(np.linalg.norm(w)))


def study():
    load = route.design.prior.load
    bc = route.design.prior.clone.bc
    parent=load(*SOURCE)
    rotation=np.asarray(parent["orientation_base"])
    cases=[]
    for delta in (-.02,0.):
        arm=bc._changed_forearm_length(bc.build_arm(),delta)
        sha=bc._digest(arm.model_dump(mode="json"))
        sources={tuple(r["goal_m"]):r for r in parent["rows"] if r["forearm_change_m"]==delta}
        if set(sources)!=set((*route.ROUTE,route.OUTSIDE)) or any(r["design_sha256"]!=sha for r in sources.values()):
            raise ValueError("Changed route roster or design digest")
        q=parent["full_pose_solver_seed_rad"]
        rows=[]
        for goal in route.ROUTE:
            src=sources[goal]
            if src["pose_target_id"]!=bc._digest([bc._digest(["arm_base","m",list(goal)]),rotation.tolist()]):
                raise ValueError("Pose target mismatch")
            row=dict(pose_target_id=src["pose_target_id"],goal_m=list(goal),independent_status=src["status"],solution=None)
            rows.append(row)
            if q is None:
                row["status"]="not_attempted_after_failure"
                continue
            sol=solve_seeded(arm,goal,rotation,q)
            accepted=(sol["within_limits"] and sol["position_error_m"]<=parent["position_tolerance_m"]
                      and sol["orientation_error_rad"]<=parent["orientation_tolerance_rad"])
            row.update(status="accepted" if accepted else "failed",solution=sol)
            q=sol["q_rad"] if accepted else None
        rejected=sources[route.OUTSIDE]
        cases.append(dict(design_sha256=sha,forearm_change_m=delta,rows=rows,
                          excluded_control=dict(pose_target_id=rejected["pose_target_id"],status=rejected["status"])))
    return dict(schema="daedalus.independent_pose_route.v1",source_sha256=SOURCE[1],cases=cases,
                ordered_pose_route_sha256=bc._digest([r["pose_target_id"] for r in cases[0]["rows"]]),
                orientation_base=rotation.tolist(),position_tolerance_m=parent["position_tolerance_m"],
                orientation_tolerance_rad=parent["orientation_tolerance_rad"],
                scope="Only accepted full-pose knots seed subsequent solves. Fixed authored orientation, independent "
                      "of the position-only policy. Between-knot motion, collisions, timing and dynamics unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
