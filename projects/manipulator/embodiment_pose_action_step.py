"""One weighted Jacobian step for a base-frame translation and extrinsic rotation increment."""
import json
import math

import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import JointType, forward_kinematics, geometric_jacobian
from .embodiment_policy import SEED, _changed_forearm_length, _digest, build_arm


def step(arm, q_rad, translation_m, rotation_vector_rad, *, frame, characteristic_length_m,
         damping_m_per_rad, step_cap_rad):
    """Command p' = p + d, R' = Exp(w) R, from the current tool pose."""
    joints = arm.actuated_joints()
    q, d, w = (np.asarray(v, dtype=float) for v in (q_rad, translation_m, rotation_vector_rad))
    if (frame != "arm_base" or d.shape != (3,) or w.shape != (3,) or q.shape != (len(joints),)
            or not all(np.isfinite(v).all() for v in (d, w, q)) or np.linalg.norm(w) > math.pi
            or any(j.type != JointType.REVOLUTE or j.clamp(x) != x for j, x in zip(joints, q))
            or not all(math.isfinite(x) and x > 0 for x in (characteristic_length_m, damping_m_per_rad, step_cap_rad))):
        raise ValueError("Expected valid revolute pose, finite base-frame delta, principal rotation and positive scales")
    jacobian = geometric_jacobian(arm, q)
    scaled = jacobian.copy()
    scaled[3:] *= characteristic_length_m
    scaled_action = np.r_[d, characteristic_length_m * w]
    u, s, vh = np.linalg.svd(scaled, full_matrices=False)
    raw = vh.T @ ((s / (s*s + damping_m_per_rad**2)) * (u.T @ scaled_action))
    norm = np.linalg.norm(raw)
    trial = q + raw * (step_cap_rad / norm if norm > step_cap_rad else 1.)
    final = np.array([j.clamp(x) for j, x in zip(joints, trial)])
    before, after = (forward_kinematics(arm, pose).tool for pose in (q, final))
    position_error = d - (after[:3, 3] - before[:3, 3])
    goal_rotation = Rotation.from_rotvec(w).as_matrix() @ before[:3, :3]
    angle_error = Rotation.from_matrix(goal_rotation @ after[:3, :3].T).as_rotvec()
    rank = int(np.linalg.matrix_rank(scaled))
    return dict(q_after_rad=final.tolist(), dq_rad=(final-q).tolist(), norm_capped=bool(norm > step_cap_rad),
                clamped_joints=[j.name for j, a, b in zip(joints, trial, final) if a != b],
                rank=rank, scaled_singular_values=s.tolist(),
                scaled_condition=float(s[0]/s[-1]) if rank == 6 else None,
                translation_residual_base_m=position_error.tolist(), rotation_residual_base_rad=angle_error.tolist(),
                translation_error_m=float(np.linalg.norm(position_error)), angle_error_rad=float(np.linalg.norm(angle_error)))


def study():
    command = dict(translation_m=[.004, -.002, .003], rotation_vector_rad=[.02, -.01, .015],
                   frame="arm_base", characteristic_length_m=.1, damping_m_per_rad=.01, step_cap_rad=.2)
    reference = build_arm()
    cases = []
    for change in (-.02, .02):
        arm = _changed_forearm_length(reference, change)
        cases.append(dict(forearm_change_m=change, design_sha256=_digest(arm.model_dump(mode="json")),
                          **step(arm, SEED, **command)))
    return dict(schema="daedalus.pose_action_step.v1", command=command, seed_q_rad=list(SEED),
                command_sha256=_digest(command), cases=cases,
                scope="Authored synthetic six-dimensional action, shared seed, one kinematic step per design. "
                      "Orientation is an extrinsic base-frame increment; no trained six-dimensional policy or clock.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
