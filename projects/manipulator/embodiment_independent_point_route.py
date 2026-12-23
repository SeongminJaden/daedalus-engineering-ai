"""Position-only IK on an authored ordering of three archived independent point targets."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_independent_point_design as design

ROUTE = ((.453,.182,.025), (.454,.181,.024), (.452,.183,.025))
OUTSIDE = (.850,.180,.020)


def study():
    src = design.prior.load(*design.SOURCE)
    bc = design.prior.clone.bc
    ids = [bc._digest(["arm_base", "m", list(p)]) for p in ROUTE]
    cases = []
    for delta in (-.02,0.):
        arm = bc._changed_forearm_length(bc.build_arm(),delta)
        geom = bc._digest(arm.model_dump(mode="json"))
        records = [r for r in src["rows"] if r["forearm_change_m"] == delta]
        points = {tuple(r["goal_m"]):r for r in records}
        if (set(points) != set((*ROUTE,OUTSIDE)) or len(records)!=4 or
                any(r["design_sha256"] != geom or r["target_id"] != bc._digest(["arm_base","m",r["goal_m"]])
                    for r in records)):
            raise ValueError("Source target roster or design mismatch")
        q = points[ROUTE[0]]["seed_q_rad"]
        initial = list(q)
        rows = []
        blocked = False
        for p in ROUTE:
            control = points[p]
            independent = control["direct_ik"]
            row = dict(target_id=control["target_id"],goal_m=list(p),
                       independent_seed_rad=control["seed_q_rad"], independent_q_rad=independent["retarget_q_rad"],
                       independent_error_m=independent["retarget_error_m"], sequential=None)
            rows.append(row)
            if blocked:
                row["status"] = "not_attempted_after_failed_waypoint"
                continue
            ik = bc.solve_position(arm,p,q,.0001,[10.]*6,70,2700.)
            proposed = ik["retarget_q_rad"]
            xyz = forward_kinematics(arm,proposed).tool_position().tolist()
            jac = position_jacobian(arm,proposed)
            sv = np.linalg.svd(jac,compute_uv=False)
            rank = int(np.linalg.matrix_rank(jac))
            dq = np.subtract(proposed,q)
            row["sequential"] = dict(seed_q_rad=q,proposed_q_rad=proposed,achieved_m=xyz,
                                     position_status=ik["position_status"], position_error_m=math.dist(xyz,p),
                                     within_joint_limits=ik["within_joint_limits"], delta_q_rad=dq.tolist(),
                                     delta_q_norm_rad=float(np.linalg.norm(dq)),position_jacobian_rank=rank,
                                     jacobian_condition=float(sv[0]/sv[-1]) if rank==3 else None,
                                     independent_q_difference_norm_rad=float(np.linalg.norm(np.subtract(proposed,independent["retarget_q_rad"]))))
            accepted = ik["position_status"]=="reached" and ik["within_joint_limits"]
            row["status"] = "accepted" if accepted else "failed"
            if accepted:
                q = proposed
            else:
                blocked = True
        rejection = bc.solve_position(arm,OUTSIDE,initial,.0001,[10.]*6,70,2700.)
        if rejection["position_status"]!="outside_reach_bound":
            raise ValueError("Negative control no longer rejected")
        cases.append(dict(design_sha256=geom,forearm_change_m=delta,route_start_q_rad=initial,
                          accepted_count=sum(r["status"]=="accepted" for r in rows),rows=rows,
                          excluded_control=dict(target_id=points[OUTSIDE]["target_id"],goal_m=OUTSIDE,
                                                position_status=rejection["position_status"],outer_reach_excess_m=rejection["outer_reach_excess_m"])))
    return dict(schema="daedalus.independent_point_route.v1",source_sha256=design.SOURCE[1],
                dataset_sha256=src["dataset_sha256"],ordered_route_sha256=bc._digest(ids),ordered_target_ids=ids,
                position_tolerance_m=.0001,cases=cases,scope="Three authored target knots; preceding accepted "
                "configuration seeds the next solve. No interpolated path, collision check, dynamics or physical validation.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
