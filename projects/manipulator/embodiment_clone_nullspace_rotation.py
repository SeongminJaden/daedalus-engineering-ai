"""Suppress one-step tool rotation after a frozen translational policy command."""
import json

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics, geometric_jacobian
from . import embodiment_clone_increment_transfer as prior

SOURCE = ("embodiment-clone-increment-transfer-v1.json",
          "ef9ec93b031c27708d8d352b0e362a6c1f6f637ac00384ad633ef0acd6c08254")
# Angular rate Jacobian and its regularizer are dimensionless (rad/rad).
ANGULAR_DAMPING = 0.01
SCALES = (1., .5, .25, .125, .0625, .03125, .015625, .0078125)


def null_direction(jac, primary):
    """Find the damped least-squares angular cancellation in ker(J_position)."""
    _, _, vt = np.linalg.svd(jac[:3], full_matrices=True)
    rank = int(np.linalg.matrix_rank(jac[:3]))
    null = vt[rank:].T
    angular = jac[3:] @ null
    angular_rank = int(np.linalg.matrix_rank(angular)) if null.shape[1] else 0
    if rank != 3 or angular_rank == 0:
        return rank, angular_rank, None
    weights = np.linalg.solve(angular.T @ angular + ANGULAR_DAMPING**2 * np.eye(null.shape[1]),
                              -angular.T @ (jac[3:] @ primary))
    return rank, angular_rank, null @ weights


def compare(arm, control, cap):
    q = np.asarray(control["q_before_rad"])
    q_primary = np.asarray(control["q_after_rad"])
    if not (np.isfinite(cap) and cap > 0 and np.linalg.norm(q_primary-q) <= cap
            and arm.within_limits(q, tol=0.) and arm.within_limits(q_primary, tol=0.)):
        raise ValueError("Invalid primary step or joint state")
    initial = forward_kinematics(arm,q).tool
    jac = geometric_jacobian(arm,q)
    primary = q_primary-q
    rank, angular_rank, correction = null_direction(jac,primary)

    def score(at):
        tool = forward_kinematics(arm,at).tool
        actual = tool[:3,3] - initial[:3,3]
        orientation = Rotation.from_matrix(tool[:3,:3] @ initial[:3,:3].T).magnitude()
        return dict(q_rad=at.tolist(), total_joint_step_rad=float(np.linalg.norm(at-q)),
                    actual_rotation_rad=float(orientation),
                    cartesian_command_residual_m=float(np.linalg.norm(control["action_m"]-actual)))

    original = score(q_primary)
    status = "abstained_rank" if correction is None else "abstained_no_feasible_improvement"
    chosen, scale = original, 0.
    if correction is not None:
        for factor in SCALES:
            at = q_primary + factor*correction
            if np.linalg.norm(at-q) > cap or not arm.within_limits(at, tol=0.):
                continue
            candidate = score(at)
            if candidate["actual_rotation_rad"] < original["actual_rotation_rad"] - 1e-12:
                chosen, scale, status = candidate, factor, "applied"
                break
    applied = np.asarray(chosen["q_rad"])-q_primary
    return dict(status=status, position_rank=rank, angular_rank_in_nullspace=angular_rank, scale=scale,
                secondary_joint_delta_rad=applied.tolist(), primary=original, secondary=chosen,
                linear_translation_change_m=(jac[:3] @ applied).tolist(),
                command_residual_change_m=chosen["cartesian_command_residual_m"]-original["cartesian_command_residual_m"])


def study():
    source = prior.load(*SOURCE)
    contract = prior.clone.contract()
    if (source["contract"] != contract or source["split"] != "development" or
            source["starts_file_sha256"] != prior.STARTS[1] or source["step_limit_rad"] != .2):
        raise ValueError("Unexpected policy contract, split or archived control")
    starts = prior.load(*prior.STARTS)
    pairs = []
    for p in source["pairs"]:
        arm = prior.clone.bc._changed_forearm_length(prior.clone.bc.build_arm(),p["forearm_change_m"])
        parent, = (s for s in starts["rows"] if s["pair_id"] == p["pair_id"])
        if (p["design_sha256"] != prior.clone.bc._digest(arm.model_dump(mode="json")) or
                parent["task_id"] != p["task_id"] or parent["design_sha256"] != p["design_sha256"]):
            raise ValueError("Design or task identity mismatch")
        sites = []
        for s in p["steps"]:
            req = s["request"]
            response = prior.clone.infer(req)
            q = s["increment"]["q_before_rad"]
            xyz = forward_kinematics(arm,q).tool_position().tolist()
            if (response != s["response"] or prior.clone.bc._digest(response) != s["response_sha256"]
                    or req["tool_xyz"] != xyz or req["goal_xyz"] != parent["goals_base_m"][s["site"]]):
                raise ValueError("Unmatched frozen observation/action")
            control = prior.joint_step.step(arm, q, response["tool_delta_xyz_m"], contract=contract["protocol"]["action"],
                                            damping_m_per_rad=source["damping_m_per_rad"],step_limit_rad=source["step_limit_rad"])
            if control != s["increment"]:
                raise ValueError("Primary step changed")
            sites.append(dict(site=s["site"], request_sha256=req["request_sha256"], response_sha256=s["response_sha256"],
                              initial_q_sha256=prior.clone.bc._digest(q), action_m=control["action_m"],
                              **compare(arm,control,source["step_limit_rad"])))
        pairs.append(dict(**{k:p[k] for k in ("pair_id","task_id","design_sha256","forearm_change_m","origin_m","start_pass")},
                          sites=sites))
    return dict(schema="daedalus.clone_nullspace_rotation.v1",sources=dict([SOURCE,prior.STARTS]),
                family=source["family"],split=source["split"],checkpoint_file_sha256=contract["checkpoint_file_sha256"],
                primary_damping_m_per_rad=source["damping_m_per_rad"],joint_step_cap_rad=source["step_limit_rad"],
                angular_damping=ANGULAR_DAMPING,trial_scales=SCALES,pairs=pairs,
                scope="Independent one-step replays from archived states on two translations of one synthetic development "
                      "family. Secondary controller prefers unchanged orientation, an authored objective external to the "
                      "position-only policy. Null-space preservation applies locally; finite FK command errors are reported. "
                      "No carried secondary trajectory, timing, collision, force, hardware or held-out evaluation.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
