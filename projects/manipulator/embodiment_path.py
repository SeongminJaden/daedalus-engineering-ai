"""Paired full-pose IK paths and joint interpolation checks before dynamic replay."""
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from .embodiment_pose import ANG_TOL, POS_TOL, COM, SEED, TARGETS, frozen_arms
from .embodiment_reserved import FROZEN_SHA256


def waypoints(start, end, intervals):
    p0, p1 = np.array(start[1]), np.array(end[1])
    r0, r1 = [Rotation.from_euler("xyz", target[2], degrees=True) for target in (start, end)]
    axis_angle = (r0.inv() * r1).as_rotvec()
    samples = []
    for index in range(intervals + 1):
        u = index / intervals
        s = u**3 * (10 - 15*u + 6*u*u)
        samples.append(dict(index=index, time_fraction=u, position_base_m=(p0 + s*(p1-p0)).tolist(),
                            rotation_base=(r0 * Rotation.from_rotvec(s*axis_angle)).as_matrix().tolist()))
    return samples


def solve_path(arm, reference):
    joints = arm.actuated_joints()
    bounds = ([j.lower_limit for j in joints], [j.upper_limit for j in joints])
    q = np.array(SEED)
    last = None
    records = []
    for sample in reference:
        p, r = np.array(sample["position_base_m"]), np.array(sample["rotation_base"])
        def residual(q_trial):
            transform = forward_kinematics(arm, q_trial).tool
            return np.r_[transform[:3, 3] - p, Rotation.from_matrix(r @ transform[:3, :3].T).as_rotvec()]
        fit = least_squares(residual, q, bounds=bounds, max_nfev=160, ftol=1e-12, xtol=1e-12, gtol=1e-12)
        pos, ang = [float(np.linalg.norm(component)) for component in np.split(fit.fun, [3])]
        solved = bool(pos <= POS_TOL and ang <= ANG_TOL and arm.within_limits(fit.x, tol=0.))
        t = forward_kinematics(arm, fit.x).tool
        records.append(dict(index=sample["index"], seed_waypoint=last, solved=solved, q_rad=fit.x.tolist(),
                            position_error_m=pos, orientation_error_rad=ang,
                            center_error_m=float(np.linalg.norm(t[:3,:3]@COM+t[:3,3]-(r@COM+p)))))
        if solved:
            q, last = fit.x, sample["index"]
    return records


def screen(arm, records, duration, speed_limit=2., accel_limit=8.):
    failures = [r["index"] for r in records if not r["solved"]]
    if failures:
        return dict(status="unresolved_ik", failed_waypoints=failures, joints=[])
    q = np.array([r["q_rad"] for r in records])
    times = np.linspace(0., duration, len(q))
    slopes = np.gradient(q, times, axis=0)
    slopes[[0, -1]] = 0.
    rows = []
    for axis, joint in enumerate(arm.actuated_joints()):
        spline = CubicHermiteSpline(times, q[:,axis], slopes[:,axis])
        extrema = []
        for order in range(3):
            # Both one-sided knot values matter for acceleration of a C1 spline.
            values = []
            for i, h in enumerate(np.diff(times)):
                poly = np.polyder(spline.c[:, i], order)
                sites = [0., h] + [z.real for z in np.roots(np.polyder(poly)) if z.imag == 0. and 0. < z.real < h]
                values.extend(np.polyval(poly, sites))
            extrema.append((float(min(values)), float(max(values))))
        lo, hi = extrema[0]
        speed, accel = [max(abs(a),abs(b)) for a,b in extrema[1:]]
        rows.append(dict(joint=joint.name, min_q_rad=lo, max_q_rad=hi, speed_rad_s=speed,
                         acceleration_rad_s2=accel, travel_pass=joint.lower_limit<=lo<=hi<=joint.upper_limit,
                         speed_pass=speed<=speed_limit, acceleration_pass=accel<=accel_limit))
    passed = all(row["travel_pass"] and row["speed_pass"] and row["acceleration_pass"] for row in rows)
    return dict(status="pass" if passed else "joint_limit_failure", failed_waypoints=[], joints=rows)


def study():
    paths = []
    for end, intervals, durations in ((TARGETS[1], 12, (2., .25)), (TARGETS[2], 4, (2.,))):
        ref = waypoints(TARGETS[0], end, intervals)
        designs = []
        for role, choice, arm in frozen_arms():
            records = solve_path(arm, ref)
            designs.append(dict(role=role, design_sha256=choice["design_sha256"], waypoints=records,
                schedules=[dict(duration_s=d, **screen(arm, records, d)) for d in durations]))
        paths.append(dict(path_id=f"forward_to_{end[0]}", reference=ref, designs=designs))
    return dict(schema="daedalus.shared_pose_path.v1", selection_sha256=FROZEN_SHA256,
                seed_q_rad=list(SEED), max_nfev=160, position_tolerance_m=POS_TOL, rotation_tolerance_rad=ANG_TOL,
                speed_limit_rad_s=2., acceleration_limit_rad_s2=8., payload_center_tool_m=COM,
                reference="Linear translation and shortest rotation with quintic time scaling.",
                interpolation="C1 cubic Hermite joint interpolation, centered knot velocities, endpoint velocities zero.",
                scope="Pose errors are checked at waypoints. Joint extrema cover each interpolating piece. Kinematic simulation only.",
                paths=paths)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
