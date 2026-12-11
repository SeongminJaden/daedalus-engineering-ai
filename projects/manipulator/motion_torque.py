"""Compare holding and moving output torques on a timed six-axis point-to-point move."""
import argparse
import json
import math

import numpy as np

from core.assembly import gravity_vector, joint_torques, position_jacobian
from core.materials import get_material
from physics.dynamics.equations import CHRISTOFFEL_STEP, coriolis_matrix, mass_matrix
from physics.dynamics.trajectory import JointTrajectory, TorqueProfile
from .arm import build_arm, starting_sections
from .spec import SPEC


def _point_acceleration(arm, q, qd, qdd, jac):
    """World acceleration J qdd + Jdot qd for a point at the tool origin."""
    speed = np.linalg.norm(qd)
    if speed == 0:
        return jac @ qdd
    direction = qd / speed
    step = CHRISTOFFEL_STEP
    derivative = (position_jacobian(arm, q + step * direction)
                  - position_jacobian(arm, q - step * direction)) / (2 * step)
    return jac @ qdd + speed * (derivative @ qd)


def _duration_interval(holding, inertia, allowed, joint_names):
    """Intersect signed torque constraints in x = 1/T² for positive durations."""
    low, high = 0., math.inf
    min_at = max_at = None
    empty = dict(feasible=False, min_duration_s=None, max_duration_s=None)
    for i, j in np.ndindex(holding.shape):
        g, h, limit = float(holding[i, j]), float(inertia[i, j]), float(allowed[j])
        site = dict(joint=joint_names[j], path_fraction=i / (len(holding) - 1))
        if h == 0:
            if abs(g) > limit:
                return dict(**empty, conflict_at=site)
            continue
        near, far = sorted(((-limit - g) / h, (limit - g) / h))
        if near > low:
            low, max_at = near, site
        if far < high:
            high, min_at = far, site
        if high <= 0 or low > high:
            return dict(**empty, conflict_at=site)
    return dict(feasible=True, min_duration_s=1 / math.sqrt(high), min_at=min_at,
                max_duration_s=1 / math.sqrt(low) if low else None, max_at=max_at)


def motion_screen(start_rad, end_rad, duration_s, limits_nm, payload_kg=3.,
                  margin=SPEC.torque_margin, samples=21):
    """Sample a quintic time law with zero endpoint velocity and acceleration."""
    arm = build_arm(starting_sections())
    start, end, limits = [np.asarray(x, dtype=float) for x in (start_rad, end_rad, limits_nm)]
    if any(v.shape != (arm.dof,) or not np.isfinite(v).all() for v in (start, end, limits)):
        raise ValueError("Expected six finite angles per pose and six finite torque limits")
    if not arm.within_limits(start) or not arm.within_limits(end):
        raise ValueError("Joint angles exceed this arm's travel")
    if not math.isfinite(duration_s) or duration_s <= 0 or type(samples) is not int or not 5 <= samples <= 129:
        raise ValueError("Expected positive finite duration and 5 to 129 samples")
    if (not math.isfinite(payload_kg) or payload_kg < 0 or not math.isfinite(margin)
            or margin < 1 or np.any(limits <= 0)):
        raise ValueError("Expected nonnegative finite mass, margin >= 1 and positive torque ratings")
    u = np.linspace(0., 1., samples)[:, None]
    delta = end - start
    q = start + (u**3 * (10 - 15*u + 6*u**2)) * delta
    # Derivatives in path fraction equal the rates of a one-second reference move.
    dq = 30 * u**2 * (1 - u)**2 * delta
    ddq = 60 * u * (1 - u) * (1 - 2*u) * delta
    times = u.ravel() * duration_s
    with np.errstate(over="ignore", invalid="ignore"):
        trajectory = JointTrajectory(times, q, dq / duration_s, ddq / duration_s / duration_s,
                                     "quintic")
    if not np.isfinite(trajectory.qd).all() or not np.isfinite(trajectory.qdd).all():
        raise ValueError("Duration produces nonfinite trajectory derivatives")
    inertia, holding = np.empty_like(q), np.empty_like(q)
    density = get_material(arm.material_id).density_kg_m3
    weight = payload_kg * gravity_vector()
    for i in range(samples):
        jac = position_jacobian(arm, q[i])
        acc = _point_acceleration(arm, q[i], dq[i], ddq[i], jac)
        holding[i] = joint_torques(arm, q[i], density, tip_force_n=weight)
        inertia[i] = (mass_matrix(arm, q[i], density) @ ddq[i]
                      + coriolis_matrix(arm, q[i], dq[i], density) @ dq[i]
                      + jac.T @ (payload_kg * acc))
    with np.errstate(over="ignore", invalid="ignore"):
        moving = holding + inertia / duration_s / duration_s
    if not np.isfinite(moving).all() or not np.isfinite(holding).all():
        raise ValueError("Nonfinite torque along the supplied motion")
    profile = TorqueProfile(times, moving, holding, trajectory)
    rms = profile.rms_torque_nm
    rows = {}
    for j, joint in enumerate(arm.actuated_joints()):
        peak = int(np.argmax(np.abs(moving[:, j])))
        static_nm = margin * float(np.max(np.abs(holding[:, j])))
        moving_nm = margin * abs(float(moving[peak, j]))
        rows[joint.name] = dict(static_required_nm=static_nm, moving_required_nm=moving_nm,
                                moving_peak_time_s=float(times[peak]), moving_rms_nm=float(rms[j]),
                                limit_nm=float(limits[j]), moving_spare_nm=float(limits[j]) - moving_nm)
    return dict(payload_kg=payload_kg, start_rad=start.tolist(), end_rad=end.tolist(),
                duration_s=duration_s, samples=samples, margin=margin, joints=rows,
                duration_interval=_duration_interval(holding, inertia, limits / margin, list(rows)),
                static_passes=all(r["static_required_nm"] <= r["limit_nm"] for r in rows.values()),
                moving_passes=all(r["moving_spare_nm"] >= 0 for r in rows.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-rad", type=float, nargs=6, required=True)
    parser.add_argument("--end-rad", type=float, nargs=6, required=True)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True)
    parser.add_argument("--duration-s", type=float, required=True)
    parser.add_argument("--payload-kg", type=float, default=3.)
    parser.add_argument("--margin", type=float, default=SPEC.torque_margin)
    parser.add_argument("--samples", type=int, default=21)
    args = parser.parse_args()
    try:
        print(json.dumps(motion_screen(**vars(args)), indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
