"""Compare holding and moving output torques on a timed six-axis point-to-point move."""
import argparse
import json
import math

import numpy as np

from core.assembly import gravity_vector, joint_torques, position_jacobian
from core.materials import get_material
from physics.dynamics.equations import CHRISTOFFEL_STEP, inverse_dynamics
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
    with np.errstate(over="ignore", invalid="ignore"):
        qd = 30 * u**2 * (1 - u)**2 * delta / duration_s
        qdd = 60 * u * (1 - u) * (1 - 2*u) * delta / duration_s / duration_s
    if not np.isfinite(qd).all() or not np.isfinite(qdd).all():
        raise ValueError("Duration produces nonfinite trajectory derivatives")
    times = u.ravel() * duration_s
    trajectory = JointTrajectory(times, q, qd, qdd, "quintic")
    moving, holding = np.empty_like(q), np.empty_like(q)
    density = get_material(arm.material_id).density_kg_m3
    weight = payload_kg * gravity_vector()
    for i in range(samples):
        jac = position_jacobian(arm, q[i])
        acc = _point_acceleration(arm, q[i], qd[i], qdd[i], jac)
        holding[i] = joint_torques(arm, q[i], density, tip_force_n=weight)
        moving[i] = inverse_dynamics(arm, q[i], qd[i], qdd[i], density,
                                     tip_force_n=weight - payload_kg * acc)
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
