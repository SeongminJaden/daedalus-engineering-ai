"""One kinematic joint increment for a frozen arm-base Cartesian displacement action."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from core.assembly import JointType, forward_kinematics, inverse_kinematics, position_jacobian
from .embodiment_policy import ACTION, SEED, _changed_forearm_length, _digest, build_arm, load_demo, load_policy

DATA = Path(__file__).resolve().parents[2] / "docs/physical_ai"
SOURCES = {
    "embodiment-demo-development-v1.json": "0cbea2f36b1b6123055970db473605ea24af762bc9423aa1aab9ca5491ec0259",
    "embodiment-policy-v1.json": "7ac513461dff3a517b90a5e7df5cb0e864dd3f0120da57359f74da84b19dbf23",
    "embodiment-policy-development-evaluation-v1.jsonl": "e887f44b7cb68b77a5a8873dda1855a3d152ef21219db328cd2cc5aa4f8f05ee",
}


def step(arm, q_rad, action_m, *, contract, damping_m_per_rad, step_limit_rad):
    joints = arm.actuated_joints()
    q, action = np.asarray(q_rad, dtype=float), np.asarray(action_m, dtype=float)
    if (contract != ACTION or q.shape != (len(joints),) or action.shape != (3,)
            or not all(j.type == JointType.REVOLUTE for j in joints)
            or not np.isfinite(q).all() or not np.isfinite(action).all()
            or not all(np.isfinite(v) and v > 0 for v in (damping_m_per_rad, step_limit_rad))):
        raise ValueError("Expected finite revolute coordinates, arm-base delta metres and positive damping and step cap")
    if any(j.clamp(x) != x for j, x in zip(joints, q)):
        raise ValueError("Starting pose outside joint limits")
    xyz = forward_kinematics(arm, q).tool_position()
    jac = position_jacobian(arm, q)
    singular = np.linalg.svd(jac, compute_uv=False)
    rank = int(np.linalg.matrix_rank(jac))
    result = inverse_kinematics(arm, xyz + action, q0=q, max_iterations=1, tolerance_m=0.,
                                damping=damping_m_per_rad, step_limit=step_limit_rad)
    delta = result.q - q
    achieved = forward_kinematics(arm, result.q).tool_position() - xyz
    return dict(q_before_rad=q.tolist(), action_m=action.tolist(), delta_q_rad=delta.tolist(),
                q_after_rad=result.q.tolist(), actual_delta_m=achieved.tolist(),
                linear_residual_m=(action - jac @ delta).tolist(), fk_residual_m=(action-achieved).tolist(),
                fk_residual_norm_m=float(np.linalg.norm(action-achieved)), hit_joint_limits=result.hit_limits,
                singular_values_m_per_rad=singular.tolist(), rank=rank,
                condition_number=float(singular[0] / singular[-1]) if rank == 3 else None)


def study(damping=.01, step_limit=.2):
    demo_path, policy_path, trace_path = [DATA / name for name in SOURCES]
    for path in (demo_path, policy_path, trace_path):
        if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCES[path.name]:
            raise ValueError(f"Changed source: {path.name}")
    demo, _ = load_demo(demo_path, "development")
    policy, _ = load_policy(policy_path)
    if "kinematic_rollout" not in demo["permitted_use"]:
        raise ValueError("Demo permission mismatch")
    ref = build_arm()
    designs = {_digest(arm.model_dump(mode="json")): arm for arm in
               (_changed_forearm_length(ref, d) for d in (-.02, 0., .02))}
    rows = []
    for line in trace_path.read_text().splitlines():
        row = json.loads(line)
        arm = designs[row["design_sha256"]]
        start, goal = row["observation"]
        action = [policy["gain"] * (g-x) for g, x in zip(goal, start)]
        if (action != row["action_m"] or goal != demo["samples"][row["sample"]]["xyz"]
                or start != forward_kinematics(arm, SEED).tool_position().tolist()
                or row["seed_q_rad"] != list(SEED)):
            raise ValueError("Archived action or observation mismatch")
        rows.append(dict(sample=row["sample"], forearm_change_m=row["forearm_change_m"], pair_id=row["pair_id"],
                         design_sha256=row["design_sha256"], source_row_id=row["row_id"],
                         **step(arm, SEED, action, contract=policy["action"], damping_m_per_rad=damping,
                                step_limit_rad=step_limit)))
    return dict(schema="daedalus.cartesian_action_step.v1", split=demo["split"], demo_id=demo["demo_id"],
                sources=SOURCES, policy_sha256=policy["content_sha256"], action_contract=ACTION,
                damping_m_per_rad=damping, step_limit_rad=step_limit, rows=rows,
                scope="Independent single steps from each archived seed on one synthetic development trajectory.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--damping", type=float, default=.01)
    parser.add_argument("--step-limit-rad", type=float, default=.2)
    args = parser.parse_args()
    print(json.dumps(study(args.damping, args.step_limit_rad), indent=2, allow_nan=False))
