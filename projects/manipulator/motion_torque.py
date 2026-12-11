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
from .payload import _parse_sections, _section_changes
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


def _apply_speed_floor(torque, floor_s, joint):
    """Intersect a torque duration interval with the exact speed lower bound."""
    if not torque["feasible"]:
        return {**torque, "conflict_constraint": "torque"}
    upper = torque["max_duration_s"]
    site = dict(joint=joint, path_fraction=.5)
    if upper is not None and floor_s > upper:
        return dict(feasible=False, min_duration_s=None, max_duration_s=None,
                    conflict_constraint="speed_floor_exceeds_torque_ceiling",
                    speed_min_duration_s=floor_s, speed_min_at=site,
                    torque_max_duration_s=upper, torque_max_at=torque["max_at"])
    if floor_s > torque["min_duration_s"]:
        return {**torque, "min_duration_s": floor_s, "min_at": site, "min_constraint": "speed"}
    return {**torque, "min_constraint": "torque" if torque["min_at"] else None}


def _cycle_rms(fractions, outbound, returning, start_hold, end_hold, outbound_s, return_s, dwell):
    """Weight each moving torque integral and post-exchange dwell by its duration."""
    period = outbound_s + return_s + sum(dwell)
    if not math.isfinite(period):
        raise ValueError("Nonfinite cycle period")
    mean_square = np.trapezoid(outbound**2, fractions, axis=0) * (outbound_s / period)
    mean_square += np.trapezoid(returning**2, fractions, axis=0) * (return_s / period)
    mean_square += (dwell[0] / period) * start_hold**2 + (dwell[1] / period) * end_hold**2
    return np.sqrt(mean_square), period


def motion_screen(start_rad, end_rad, duration_s, limits_nm, payload_kg=3.,
                  margin=SPEC.torque_margin, samples=21, *, speed_limits_rad_s=None,
                  continuous_limits_nm=None, endpoint_dwells_s=(0., 0.), return_payload_kg=None,
                  return_duration_s=None, section_overrides=None):
    """Screen the reference arm, optionally comparing a second tube design on the same move."""
    sections = starting_sections()
    baseline_arm = build_arm(sections)
    options = dict(start_rad=start_rad, end_rad=end_rad, duration_s=duration_s, limits_nm=limits_nm,
                   payload_kg=payload_kg, margin=margin, samples=samples, speed_limits_rad_s=speed_limits_rad_s,
                   continuous_limits_nm=continuous_limits_nm, endpoint_dwells_s=endpoint_dwells_s,
                   return_payload_kg=return_payload_kg, return_duration_s=return_duration_s)
    if section_overrides is None:
        return _evaluate_motion(baseline_arm, **options)
    changes = _section_changes(sections, section_overrides)
    candidate_arm = build_arm(sections | section_overrides)
    baseline = _evaluate_motion(baseline_arm, **options)
    candidate = _evaluate_motion(candidate_arm, **options)
    density = get_material(candidate_arm.material_id).density_kg_m3
    baseline["link_mass_kg"] = baseline_arm.total_mass_kg(density)
    candidate["link_mass_kg"] = candidate_arm.total_mass_kg(density)
    quantities = ("static_required_nm", "moving_required_nm", "moving_rms_nm",
                  "return_peak_required_nm", "cycle_rms_nm")
    deltas = {joint: {key: row[key] - baseline["joints"][joint][key] for key in quantities if key in row}
              for joint, row in candidate["joints"].items()}
    return dict(sections=changes, baseline=baseline, candidate=candidate, delta_by_joint=deltas,
                delta_link_mass_kg=candidate["link_mass_kg"] - baseline["link_mass_kg"])


def _evaluate_motion(arm, start_rad, end_rad, duration_s, limits_nm, payload_kg, margin, samples,
                     speed_limits_rad_s, continuous_limits_nm, endpoint_dwells_s, return_payload_kg,
                     return_duration_s):
    """Sample a quintic time law with zero endpoint velocity and acceleration."""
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
    return_s = duration_s if return_duration_s is None else return_duration_s
    if not math.isfinite(return_s) or return_s <= 0:
        raise ValueError("Expected positive finite return duration")
    if return_payload_kg is not None and (not math.isfinite(return_payload_kg) or return_payload_kg < 0):
        raise ValueError("Expected a nonnegative finite return payload in kg")
    if speed_limits_rad_s is not None:
        speeds = np.asarray(speed_limits_rad_s, dtype=float)
        if speeds.shape != (arm.dof,) or not np.isfinite(speeds).all() or np.any(speeds <= 0):
            raise ValueError("Expected six positive finite output speed ratings in rad/s")
    dwell = np.asarray(endpoint_dwells_s, dtype=float)
    if dwell.shape != (2,) or not np.isfinite(dwell).all() or np.any(dwell < 0):
        raise ValueError("Expected two finite nonnegative endpoint dwells in seconds")
    if continuous_limits_nm is not None:
        continuous = np.asarray(continuous_limits_nm, dtype=float)
        if continuous.shape != (arm.dof,) or not np.isfinite(continuous).all() or np.any(continuous <= 0):
            raise ValueError("Expected six positive finite continuous torque ratings in N m")
    elif np.any(dwell) and return_payload_kg is None and return_duration_s is None:
        raise ValueError("Supply continuous torque ratings or return leg settings to screen endpoint dwells")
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
    gravity = gravity_vector()
    gravity_per_kg, inertia_per_kg = np.empty_like(q), np.empty_like(q)
    for i in range(samples):
        jac = position_jacobian(arm, q[i])
        acc = _point_acceleration(arm, q[i], dq[i], ddq[i], jac)
        gravity_per_kg[i] = -jac.T @ gravity
        inertia_per_kg[i] = jac.T @ acc
        holding[i] = joint_torques(arm, q[i], density)
        inertia[i] = (mass_matrix(arm, q[i], density) @ ddq[i]
                      + coriolis_matrix(arm, q[i], dq[i], density) @ dq[i])
    returning_mass = payload_kg if return_payload_kg is None else return_payload_kg
    return_hold = holding + returning_mass * gravity_per_kg
    return_inertia = inertia + returning_mass * inertia_per_kg
    holding += payload_kg * gravity_per_kg
    inertia += payload_kg * inertia_per_kg
    with np.errstate(over="ignore", invalid="ignore"):
        moving = holding + inertia / duration_s / duration_s
        # Reversing the path preserves its normalized acceleration and quadratic velocity terms.
        returning = (return_hold + return_inertia / return_s / return_s)[::-1]
    if not all(np.isfinite(v).all() for v in (moving, returning, holding, return_hold)):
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
    report = dict(payload_kg=payload_kg, start_rad=start.tolist(), end_rad=end.tolist(),
                duration_s=duration_s, samples=samples, margin=margin, joints=rows,
                duration_interval=_duration_interval(holding, inertia, limits / margin, list(rows)),
                static_passes=all(r["static_required_nm"] <= r["limit_nm"] for r in rows.values()),
                moving_passes=all(r["moving_spare_nm"] >= 0 for r in rows.values()))
    if speed_limits_rad_s is not None:
        # max 30*u²*(1-u)² = 15/8, attained at u=1/2 for every moving joint.
        maximum = (15 / 8) * np.abs(delta)
        floors = maximum / speeds
        if not np.isfinite(floors).all():
            raise ValueError("Speed ratings produce a nonfinite duration bound")
        for name, value, limit in zip(rows, maximum / duration_s, speeds, strict=True):
            rows[name].update(peak_speed_rad_s=float(value), speed_limit_rad_s=float(limit),
                              speed_spare_rad_s=float(limit - value))
        index = int(np.argmax(floors))
        floor_s = float(floors[index])
        report["speed_passes"] = duration_s >= floor_s
        report["combined_passes"] = report["moving_passes"] and report["speed_passes"]
        report["combined_duration_interval"] = _apply_speed_floor(
            report["duration_interval"], floor_s, list(rows)[index])
    if continuous_limits_nm is not None or return_payload_kg is not None or return_duration_s is not None:
        rms_cycle, period = _cycle_rms(u.ravel(), moving, returning, holding[0], return_hold[-1],
                                       duration_s, return_s, dwell)
        for j, row in enumerate(rows.values()):
            peak = int(np.argmax(np.abs(returning[:, j])))
            required = margin * abs(float(returning[peak, j]))
            row.update(return_peak_required_nm=required, return_peak_time_s=float(u[peak, 0] * return_s),
                       return_peak_spare_nm=float(limits[j]) - required,
                       start_dwell_holding_nm=float(holding[0, j]),
                       end_dwell_holding_nm=float(return_hold[-1, j]), cycle_rms_nm=float(rms_cycle[j]))
        return_passes = all(r["return_peak_spare_nm"] >= 0 for r in rows.values())
        cycle = dict(period_s=float(period), outbound_duration_s=duration_s, return_duration_s=return_s,
                     start_dwell_s=float(dwell[0]), end_dwell_s=float(dwell[1]),
                     outbound_payload_kg=payload_kg, return_payload_kg=returning_mass,
                     outbound_peak_passes=report["moving_passes"], return_peak_passes=return_passes,
                     passes=report["moving_passes"] and return_passes and report.get("speed_passes", True))
        if return_s == duration_s:
            cycle["leg_duration_s"] = duration_s
        if speed_limits_rad_s is not None:
            for row, peak_speed, limit in zip(rows.values(), maximum / return_s, speeds, strict=True):
                row.update(return_peak_speed_rad_s=float(peak_speed),
                           return_speed_spare_rad_s=float(limit - peak_speed))
            cycle["outbound_speed_passes"] = report["speed_passes"]
            cycle["return_speed_passes"] = return_s >= floor_s
            cycle["passes"] = cycle["passes"] and cycle["return_speed_passes"]
        if continuous_limits_nm is not None:
            for row, limit in zip(rows.values(), continuous, strict=True):
                required = margin * row["cycle_rms_nm"]
                row.update(cycle_required_nm=required, continuous_limit_nm=float(limit),
                           continuous_spare_nm=float(limit) - required)
            cycle["continuous_passes"] = all(r["continuous_spare_nm"] >= 0 for r in rows.values())
            cycle["passes"] = cycle["passes"] and cycle["continuous_passes"]
        report["cycle"] = cycle
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-rad", type=float, nargs=6, required=True)
    parser.add_argument("--end-rad", type=float, nargs=6, required=True)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True)
    parser.add_argument("--duration-s", type=float, required=True)
    parser.add_argument("--payload-kg", type=float, default=3.)
    parser.add_argument("--return-duration-s", type=float, help="Return travel time, defaults to outbound duration")
    parser.add_argument("--return-payload-kg", type=float,
                        help="Return point mass after exchange at the end, defaults to outbound mass")
    parser.add_argument("--margin", type=float, default=SPEC.torque_margin)
    parser.add_argument("--speed-limits-rad-s", type=float, nargs=6,
                        help="Symmetric output speed ratings for J1 through J6 in rad/s")
    parser.add_argument("--continuous-limits-nm", type=float, nargs=6,
                        help="Continuous RMS output torque ratings for the loaded round trip")
    parser.add_argument("--endpoint-dwells-s", type=float, nargs=2, metavar=("START", "END"),
                        default=(0., 0.), help="Loaded holding time per endpoint in the repeated cycle")
    parser.add_argument("--compare-section", nargs=4, action="append",
                        metavar=("LINK", "HEIGHT_M", "WIDTH_M", "WALL_M"),
                        help="Compare an alternate link section, repeat for multiple links")
    parser.add_argument("--samples", type=int, default=21)
    args = parser.parse_args()
    try:
        options = vars(args)
        options["section_overrides"] = _parse_sections(options.pop("compare_section"))
        print(json.dumps(motion_screen(**options), indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
