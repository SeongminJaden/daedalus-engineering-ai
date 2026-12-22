"""Local joint displacement per metre along each frozen bench target chord."""
import json

import numpy as np
from core.assembly import position_jacobian

from . import embodiment_heldout_policy_structure as source


def directional_solution(jacobian, chord):
    length = np.linalg.norm(chord)
    if length == 0:
        return dict(status="coincident_goals", solution=None)
    direction = np.asarray(chord) / length
    dq, _, rank, _ = np.linalg.lstsq(jacobian, direction, rcond=1e-12)
    residual = float(np.linalg.norm(jacobian @ dq - direction))
    if residual > 1e-9:
        return dict(status="direction_outside_jacobian_range", solution=None, residual=residual)
    return dict(status="assessed", solution=dict(direction_base=direction.tolist(), jacobian_rank=int(rank),
                joint_rad_per_m=dq.tolist(), norm_rad_per_m=float(np.linalg.norm(dq)), residual=residual))


def study():
    bc = source.retarget.bc
    data = source.retarget.frozen.load(*source.SOURCE)
    records = []
    for c in data["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(), c["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != c["design_sha256"]:
            raise ValueError("Changed arm identity")
        for policy, trial in c["policies"].items():
            samples = trial["samples"]
            for i,r in enumerate(samples):
                nxt = samples[i+1] if i+1 < len(samples) else None
                q = r["ik"]["retarget_q_rad"]
                row = dict(design_sha256=c["design_sha256"], length_m=c["forearm_length_m"],
                           policy=policy, sample=i, pose_sha256=bc._digest(q), parent_row_sha256=bc._digest(r),
                           pair_id=r["pair_id"], joint_names=c["joint_names"], source_status=r["ik"]["position_status"],
                           next_site_pass=nxt["passes"] if nxt else None)
                if not r["passes"] or nxt is None:
                    row.update(status="start_not_accepted" if not r["passes"] else "no_next_goal", solution=None)
                else:
                    if min(min(x-j.lower_limit,j.upper_limit-x) for x,j in zip(q,arm.actuated_joints())) <= 1e-8:
                        raise ValueError("Active travel boundary needs a constrained tangent calculation")
                    chord = np.subtract(nxt["goal_m"], r["goal_m"])
                    row.update(directional_solution(position_jacobian(arm,q),chord))
                records.append(row)
    return dict(schema="daedalus.heldout_directional_motion.v1", retarget_sha256=source.SOURCE[1],
                trajectory_group_id=data["trajectory_group_id"],split=data["split"],
                checkpoint_sha256=data["checkpoint_content_sha256"], teacher_sha256=data["teacher_content_sha256"],
                records=records,scope="Local least Euclidean joint displacement per metre of infinitesimal TCP "
                "translation along the registered goal-to-goal chord. Tool rotation free; no time law, trajectory "
                "execution, finite-step viability or reach inference. Exploratory reused held-out static poses.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
