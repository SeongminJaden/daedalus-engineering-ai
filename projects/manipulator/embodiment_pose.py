"""Compare frozen arms holding shared synthetic base-frame tool poses under a point load."""
import json
import math

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics, transform_point
from .embodiment_forward import SEED, frozen_arms, hold
from .embodiment_reserved import FROZEN_SHA256


TARGETS = (
    ("forward", (.46, .20, .04), (0., 0., 0.)),
    ("offset", (.42, .24, -.035), (10., -12., 15.)),
    ("distant_control", (.85, .20, .04), (0., 0., 0.)),
)
COM = (.04, .02, 0.)
POS_TOL = ANG_TOL = 1e-7
COM_TOL = 2.5e-7


def solve(arm, position, rotation):
    def residual(q):
        t = forward_kinematics(arm, q).tool
        angle = Rotation.from_matrix(rotation @ t[:3, :3].T).as_rotvec()
        return np.r_[t[:3, 3] - position, angle]

    joints = arm.actuated_joints()
    fit = least_squares(residual, SEED, bounds=([j.lower_limit for j in joints],
                        [j.upper_limit for j in joints]), max_nfev=160,
                        ftol=1e-12, xtol=1e-12, gtol=1e-12)
    t = forward_kinematics(arm, fit.x).tool
    pos_error = math.dist(t[:3, 3], position)
    angle_error = Rotation.from_matrix(rotation @ t[:3, :3].T).magnitude()
    within = arm.within_limits(fit.x, tol=0.)
    return dict(q_rad=fit.x.tolist(), nfev=fit.nfev, tool_base_transform=t.tolist(),
                payload_center_base_m=transform_point(t, COM).tolist(),
                position_error_m=pos_error, orientation_error_rad=angle_error,
                within_joint_limits=within, solved=bool(within and pos_error <= POS_TOL and angle_error <= ANG_TOL))


def study():
    arms = list(frozen_arms())
    targets = []
    for name, position, angles in TARGETS:
        rotation = Rotation.from_euler("xyz", angles, degrees=True).as_matrix()
        expected = np.asarray(position) + rotation @ COM
        designs = []
        for role, choice, arm in arms:
            ik = solve(arm, position, rotation)
            designs.append(dict(role=role, design_sha256=choice["design_sha256"], ik=ik,
                                center_target_error_m=math.dist(ik["payload_center_base_m"], expected), holds=[]))
        separation = math.dist(*(d["ik"]["payload_center_base_m"] for d in designs))
        aligned = separation <= COM_TOL and all(d["center_target_error_m"] <= COM_TOL for d in designs)
        eligible = all(d["ik"]["solved"] for d in designs) and aligned
        if eligible:
            for design, (_, _, arm) in zip(designs, arms):
                for shoulder in (10., 2.):
                    run = hold(arm, [10., shoulder, 10., 10., 10., 10.], .0025, 40, .5, COM,
                               initial_q=design["ik"]["q_rad"], path_target=position)
                    errors = [design["ik"]["position_error_m"]] + [s["target_error_m"] for s in run["path"]]
                    final = forward_kinematics(arm, run["final_q_rad"]).tool
                    design["holds"].append(dict(output_limits_nm=run["output_limits_nm"],
                        rms_position_error_m=math.sqrt(np.mean(np.square(errors))), peak_position_error_m=max(errors),
                        final_orientation_error_rad=Rotation.from_matrix(rotation @ final[:3, :3].T).magnitude(),
                        final_center_error_m=math.dist(transform_point(final, COM), expected),
                        peak_tool_speed_m_s=max(s["tool_speed_m_s"] for s in run["path"]),
                        clipped_steps_by_joint=run["saturated_steps_by_joint"], elapsed_s=run["elapsed_s"],
                        within_sampled_joint_limits=run["within_sampled_joint_limits"]))
        targets.append(dict(target_id=name, target_base_m=position, target_base_rotation=rotation.tolist(),
                            expected_center_base_m=expected.tolist(), pair_center_separation_m=separation,
                            initial_centers_matched=aligned, comparison_run=eligible, designs=designs))
    return dict(schema="daedalus.shared_pose_hold.v1", selection_sha256=FROZEN_SHA256,
                ik_seed_q_rad=list(SEED), ik_max_nfev=160, ik_position_tolerance_m=POS_TOL,
                ik_orientation_tolerance_rad=ANG_TOL, center_tolerance_m=COM_TOL, dt_s=.0025, steps=40,
                payload_kg=.5, payload_com_tool_m=COM,
                model="Synthetic rigid joint posture holds at independently solved initial poses, ideal torque clipping.",
                targets=targets)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
