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


def _duration_interval(holding, inertia, allowed, joint_names, fractions=None):
    """Intersect signed torque constraints in x = 1/T² for positive durations."""
    if fractions is None:
        fractions = np.linspace(0., 1., len(holding))
    low, high = 0., math.inf
    min_at = max_at = None
    empty = dict(feasible=False, min_duration_s=None, max_duration_s=None)
    for i, j in np.ndindex(holding.shape):
        g, h, limit = float(holding[i, j]), float(inertia[i, j]), float(allowed[j])
        site = dict(joint=joint_names[j], path_fraction=float(fractions[i]))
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


def _apply_duration_floor(torque, floor_s, joint, constraint="speed", fraction=.5):
    """Intersect a torque duration interval with an exact kinematic lower bound."""
    if not torque["feasible"]:
        return {**torque, "conflict_constraint": "torque"}
    upper = torque["max_duration_s"]
    site = dict(joint=joint, path_fraction=fraction)
    if upper is not None and floor_s > upper:
        return dict(feasible=False, min_duration_s=None, max_duration_s=None,
                    conflict_constraint=f"{constraint}_floor_exceeds_torque_ceiling",
                    **{f"{constraint}_min_duration_s": floor_s, f"{constraint}_min_at": site},
                    torque_max_duration_s=upper, torque_max_at=torque["max_at"])
    if floor_s > torque["min_duration_s"]:
        return {**torque, "min_duration_s": floor_s, "min_at": site, "min_constraint": constraint}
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


def _shaft_energy(times, power, peak_power):
    """Integrate signed work on each linear segment of the base power grid."""
    if not np.isfinite(power).all() or not np.isfinite(peak_power).all():
        raise ValueError("Nonfinite shaft power along the supplied motion")
    driving = braking = 0.
    for dt, left, right in zip(np.diff(times), power[:-1], power[1:], strict=True):
        if (left < 0 < right) or (right < 0 < left):
            # Split at the interpolated zero before integrating either sign.
            pos, neg = max(left, right), min(left, right)
            driving += .5 * dt * pos * (pos / (pos - neg))
            braking += .5 * dt * neg * (-neg / (pos - neg))
        else:
            work = .5 * dt * (left + right)
            driving += max(work, 0.)
            braking += min(work, 0.)
    if not math.isfinite(driving) or not math.isfinite(braking):
        raise ValueError("Nonfinite shaft work along the supplied motion")
    return dict(peak_driving_w=float(max(0., max(peak_power))),
                peak_braking_w=float(min(0., min(peak_power))),
                driving_work_j=float(driving), braking_work_j=float(braking),
                net_work_j=float(driving + braking))


def _transmission_work(shaft, efficiencies):
    """Apply constant directional efficiencies to the zero-split joint work integral."""
    driving, braking = shaft["driving_work_j"], shaft["braking_work_j"]
    eta_drive, eta_back = efficiencies
    motor_driving = driving / eta_drive
    motor_braking = braking * eta_back
    loss = (motor_driving - driving) + (motor_braking - braking)
    if not math.isfinite(loss):
        raise ValueError("Nonfinite mechanical transmission loss")
    return dict(joint_net_work_j=driving + braking, motor_net_work_j=motor_driving + motor_braking,
                loss_j=loss)


def _arm_shaft(times, power, peak_times, peak_power, joint_work):
    """Combine synchronized signed shaft powers before finding each extremum."""
    net = _shaft_energy(times, power.sum(axis=1), peak_power.sum(axis=1))
    driving = np.maximum(peak_power, 0.).sum(axis=1)
    braking = np.minimum(peak_power, 0.).sum(axis=1)
    peak_drive, peak_brake = int(np.argmax(driving)), int(np.argmin(braking))
    return dict(peak_concurrent_driving_w=float(driving[peak_drive]),
                peak_concurrent_driving_time_s=float(peak_times[peak_drive]),
                peak_concurrent_braking_w=float(braking[peak_brake]),
                peak_concurrent_braking_time_s=float(peak_times[peak_brake]),
                peak_net_driving_w=net["peak_driving_w"], peak_net_braking_w=net["peak_braking_w"],
                gross_driving_work_j=math.fsum(r["driving_work_j"] for r in joint_work),
                gross_braking_work_j=math.fsum(r["braking_work_j"] for r in joint_work),
                net_work_j=net["net_work_j"])


def _power_screen(shaft, driving_limit_w, braking_limit_w):
    """Compare nonnegative cap magnitudes to concurrent physical shaft powers."""
    checks = {}
    for name, cap in (("driving", driving_limit_w), ("braking", braking_limit_w)):
        if cap is not None:
            demand = abs(shaft[f"peak_concurrent_{name}_w"])
            checks[name] = dict(demand_w=demand, limit_w=cap, spare_w=cap - demand,
                                peak_time_s=shaft[f"peak_concurrent_{name}_time_s"],
                                passes=demand <= cap)
    checks["passes"] = all(check["passes"] for check in checks.values())
    return checks


def _peak_probes(torques):
    """Estimate the location of each joint's largest observed absolute peak."""
    sites = set()
    n = len(torques)
    for series in np.abs(torques).T:
        if np.all(series == series[0]):
            continue
        i = int(np.argmax(series))
        if i == 0 or i == n - 1:
            offset = .5 if i == 0 else -.5
        else:
            left, centre, right = series[i-1:i+2]
            curvature = (centre - left) + (centre - right)
            if curvature == 0:
                continue
            offset = .5 * (right - left) / curvature
        if offset:
            sites.add((i + offset) / (n - 1))
    return sites


def _motor_curve_leg(torque, velocity, times, ratio, zero_nm, max_speed, end_nm, margin, braking=None, efficiencies=(1., 1.)):
    """Map synchronized output loads to shaft demand with directional moving efficiency."""
    speed = ratio * velocity
    motor_torque = torque / ratio
    absorbing = ((speed < 0) & (motor_torque > 0)) | ((speed > 0) & (motor_torque < 0))
    driving_eta, backdriving_eta = efficiencies
    motor_torque[absorbing] *= backdriving_eta
    motor_torque[(speed != 0) & ~absorbing] /= driving_eta
    demand = margin * np.abs(motor_torque)
    if not np.isfinite(speed).all() or not np.isfinite(demand).all():
        raise ValueError("Nonfinite motor speed or torque")
    magnitude = np.abs(speed)
    if np.max(magnitude) > max_speed:
        i = int(np.argmax(magnitude))
        available = spare = None
        reason = "outside_speed_range"
    else:
        ratings = np.interp(magnitude, [0., max_speed], [zero_nm, end_nm])
        if braking is not None:
            ratings[absorbing] = np.interp(magnitude[absorbing], [0., max_speed], braking)
        slack = ratings - demand
        i = int(np.argmin(slack))
        available, spare = float(ratings[i]), float(slack[i])
        reason = "within_curve" if spare >= 0 else "torque_exceeds_curve"
    mode = "holding" if speed[i] == 0 else "braking" if absorbing[i] else "unloaded" if motor_torque[i] == 0 else "driving"
    return dict(passes=reason == "within_curve", status=reason, operating_mode=mode, time_s=float(times[i]),
                motor_speed_rad_s=float(speed[i]), motor_torque_nm=float(motor_torque[i]),
                required_nm=float(demand[i]), available_nm=available, spare_nm=spare)


def motion_screen(start_rad, end_rad, duration_s, limits_nm, payload_kg=3.,
                  margin=SPEC.torque_margin, samples=21, *, speed_limits_rad_s=None,
                  continuous_limits_nm=None, endpoint_dwells_s=(0., 0.), return_payload_kg=None,
                  return_duration_s=None, section_overrides=None, refine_peaks=False,
                  driving_power_limit_w=None, braking_power_limit_w=None, acceleration_limits_rad_s2=None,
                  jerk_limits_rad_s3=None, motor_curves=None, braking_curves=None, transmission_efficiencies=None,
                  transmission_loss_limits_w=None, max_cycle_time_s=None):
    """Screen the reference arm, optionally comparing a second tube design on the same move."""
    sections = starting_sections()
    baseline_arm = build_arm(sections)
    options = dict(start_rad=start_rad, end_rad=end_rad, duration_s=duration_s, limits_nm=limits_nm,
                   payload_kg=payload_kg, margin=margin, samples=samples, speed_limits_rad_s=speed_limits_rad_s,
                   continuous_limits_nm=continuous_limits_nm, endpoint_dwells_s=endpoint_dwells_s,
                   return_payload_kg=return_payload_kg, return_duration_s=return_duration_s, refine_peaks=refine_peaks,
                   driving_power_limit_w=driving_power_limit_w, braking_power_limit_w=braking_power_limit_w,
                   acceleration_limits_rad_s2=acceleration_limits_rad_s2, jerk_limits_rad_s3=jerk_limits_rad_s3,
                   motor_curves=motor_curves, braking_curves=braking_curves, transmission_efficiencies=transmission_efficiencies,
                   transmission_loss_limits_w=transmission_loss_limits_w, max_cycle_time_s=max_cycle_time_s)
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
                     return_duration_s, refine_peaks, driving_power_limit_w, braking_power_limit_w,
                     acceleration_limits_rad_s2, jerk_limits_rad_s3, motor_curves, braking_curves, transmission_efficiencies,
                     transmission_loss_limits_w, max_cycle_time_s):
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
    if max_cycle_time_s is not None and (not math.isfinite(max_cycle_time_s) or max_cycle_time_s <= 0):
        raise ValueError("Maximum cycle time must be finite and positive")
    return_s = duration_s if return_duration_s is None else return_duration_s
    if not math.isfinite(return_s) or return_s <= 0:
        raise ValueError("Expected positive finite return duration")
    if return_payload_kg is not None and (not math.isfinite(return_payload_kg) or return_payload_kg < 0):
        raise ValueError("Expected a nonnegative finite return payload in kg")
    if speed_limits_rad_s is not None:
        speeds = np.asarray(speed_limits_rad_s, dtype=float)
        if speeds.shape != (arm.dof,) or not np.isfinite(speeds).all() or np.any(speeds <= 0):
            raise ValueError("Expected six positive finite output speed ratings in rad/s")
    # Exact maxima of the absolute second and third derivatives of the unit quintic.
    derivatives = []
    for name, unit, order, coeff, fraction, ratings in (
        ("acceleration", "rad_s2", 2, 10 / math.sqrt(3), (3 - math.sqrt(3)) / 6, acceleration_limits_rad_s2),
        ("jerk", "rad_s3", 3, 60., 0., jerk_limits_rad_s3),
    ):
        if ratings is None:
            continue
        values = np.asarray(ratings, dtype=float)
        if values.shape != (arm.dof,) or not np.isfinite(values).all() or np.any(values <= 0):
            raise ValueError(f"Expected six positive finite {name} limits")
        maximum = coeff * np.abs(end - start)
        root = np.sqrt if order == 2 else np.cbrt
        floors = root(maximum) / root(values)
        j = int(np.argmax(floors))
        derivatives.append((name, unit, order, fraction, values, maximum, float(floors[j]), j))
    power_caps = driving_power_limit_w is not None or braking_power_limit_w is not None
    if any(cap is not None and (not math.isfinite(cap) or cap < 0)
           for cap in (driving_power_limit_w, braking_power_limit_w)):
        raise ValueError("Power limits must be finite nonnegative magnitudes in watts")
    dwell = np.asarray(endpoint_dwells_s, dtype=float)
    if dwell.shape != (2,) or not np.isfinite(dwell).all() or np.any(dwell < 0):
        raise ValueError("Expected two finite nonnegative endpoint dwells in seconds")
    if continuous_limits_nm is not None:
        continuous = np.asarray(continuous_limits_nm, dtype=float)
        if continuous.shape != (arm.dof,) or not np.isfinite(continuous).all() or np.any(continuous <= 0):
            raise ValueError("Expected six positive finite continuous torque ratings in N m")
    elif np.any(dwell) and return_payload_kg is None and return_duration_s is None and not power_caps and not derivatives and not motor_curves and max_cycle_time_s is None:
        raise ValueError("Supply continuous ratings, power limits or return leg settings to screen endpoint dwells")
    curves = {}
    names = [j.name for j in arm.actuated_joints()]
    for joint, ratio, zero_nm, max_speed, end_nm in motor_curves or ():
        ratio, zero_nm, max_speed, end_nm = map(float, (ratio, zero_nm, max_speed, end_nm))
        if (joint not in names or joint in curves or not all(map(math.isfinite, (ratio, zero_nm, max_speed, end_nm)))
                or ratio == 0 or zero_nm <= 0 or max_speed <= 0 or not 0 <= end_nm <= zero_nm):
            raise ValueError("Motor curve requires a unique known joint, nonzero ratio, positive max speed, and 0 <= end torque <= positive standstill torque")
        curves[joint] = (ratio, zero_nm, max_speed, end_nm)
    brakes = {}
    for joint, zero_nm, end_nm in braking_curves or ():
        zero_nm, end_nm = float(zero_nm), float(end_nm)
        if (joint not in curves or joint in brakes or not math.isfinite(zero_nm) or not math.isfinite(end_nm)
                or not 0 <= end_nm <= zero_nm):
            raise ValueError("Braking curve requires a distinct modeled joint and finite 0 <= end torque <= zero-speed intercept")
        brakes[joint] = (zero_nm, end_nm)
    efficiencies = {}
    for joint, driving, backdriving in transmission_efficiencies or ():
        driving, backdriving = float(driving), float(backdriving)
        if joint not in curves or joint in efficiencies or not (0 < driving <= 1 and 0 < backdriving <= 1):
            raise ValueError("Transmission efficiency requires a distinct modeled joint and two efficiencies in (0, 1]")
        efficiencies[joint] = (driving, backdriving)
    loss_limits = {}
    for joint, limit in transmission_loss_limits_w or ():
        limit = float(limit)
        if joint not in curves or joint in loss_limits or not math.isfinite(limit) or limit <= 0.:
            raise ValueError("Mean transmission loss limit requires a distinct modeled joint and a positive finite wattage")
        loss_limits[joint] = limit
    delta = end - start
    density = get_material(arm.material_id).density_kg_m3
    gravity = gravity_vector()
    returning_mass = payload_kg if return_payload_kg is None else return_payload_kg

    def evaluate_at(u):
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
        gravity_per_kg, inertia_per_kg = np.empty_like(q), np.empty_like(q)
        for i in range(len(u)):
            jac = position_jacobian(arm, q[i])
            acc = _point_acceleration(arm, q[i], dq[i], ddq[i], jac)
            gravity_per_kg[i] = -jac.T @ gravity
            inertia_per_kg[i] = jac.T @ acc
            holding[i] = joint_torques(arm, q[i], density)
            inertia[i] = (mass_matrix(arm, q[i], density) @ ddq[i]
                          + coriolis_matrix(arm, q[i], dq[i], density) @ dq[i])
        return_hold = holding + returning_mass * gravity_per_kg
        return_inertia = inertia + returning_mass * inertia_per_kg
        holding += payload_kg * gravity_per_kg
        inertia += payload_kg * inertia_per_kg
        with np.errstate(over="ignore", invalid="ignore"):
            moving = holding + inertia / duration_s / duration_s
            # Reversing the path preserves its normalized acceleration and quadratic velocity terms.
            returning = return_hold + return_inertia / return_s / return_s
        if not all(np.isfinite(v).all() for v in (moving, returning, holding, return_hold)):
            raise ValueError("Nonfinite torque along the supplied motion")
        return trajectory, holding, inertia, moving, return_hold, returning

    u = np.linspace(0., 1., samples)[:, None]
    trajectory, holding, inertia, moving, return_hold, return_at_pose = evaluate_at(u)
    times = trajectory.time_s
    returning = return_at_pose[::-1]
    fractions = u.ravel()
    peak_hold, peak_inertia, peak_moving, peak_return = holding, inertia, moving, return_at_pose
    if refine_peaks:
        # Both traces are indexed from start to end in physical pose here.
        sites = sorted((_peak_probes(moving) | _peak_probes(return_at_pose)) - set(fractions))
        if sites:
            _, probe_hold, probe_inertia, probe_move, _, probe_return = evaluate_at(np.asarray(sites)[:, None])
            fractions = np.concatenate((fractions, sites))
            order = np.argsort(fractions)
            fractions = fractions[order]
            peak_hold = np.vstack((holding, probe_hold))[order]
            peak_inertia = np.vstack((inertia, probe_inertia))[order]
            peak_moving = np.vstack((moving, probe_move))[order]
            peak_return = np.vstack((return_at_pose, probe_return))[order]
    profile = TorqueProfile(times, moving, holding, trajectory)
    rms = profile.rms_torque_nm
    # For a given spatial pose, the return angular velocity reverses sign.
    w = fractions[:, None]
    dq_peak = 30 * w**2 * (1 - w)**2 * delta
    out_power = moving * trajectory.qd
    out_peak_power = peak_moving * (dq_peak / duration_s)
    rows = {}
    for j, joint in enumerate(arm.actuated_joints()):
        peak = int(np.argmax(np.abs(peak_moving[:, j])))
        static_nm = margin * float(np.max(np.abs(peak_hold[:, j])))
        moving_nm = margin * abs(float(peak_moving[peak, j]))
        rows[joint.name] = dict(outbound_shaft=_shaft_energy(times, out_power[:, j], out_peak_power[:, j]),
                                static_required_nm=static_nm, moving_required_nm=moving_nm,
                                moving_peak_time_s=float(fractions[peak] * duration_s), moving_rms_nm=float(rms[j]),
                                limit_nm=float(limits[j]), moving_spare_nm=float(limits[j]) - moving_nm)
    report = dict(payload_kg=payload_kg, start_rad=start.tolist(), end_rad=end.tolist(),
                duration_s=duration_s, samples=samples, margin=margin, joints=rows,
                duration_interval=_duration_interval(peak_hold, peak_inertia, limits / margin, list(rows), fractions),
                static_passes=all(r["static_required_nm"] <= r["limit_nm"] for r in rows.values()),
                moving_passes=all(r["moving_spare_nm"] >= 0 for r in rows.values()))
    report["outbound_arm_shaft"] = _arm_shaft(
        times, out_power, fractions * duration_s, out_peak_power, [r["outbound_shaft"] for r in rows.values()])
    if refine_peaks:
        report["peak_sample_count"] = len(fractions)
    floor_s = 0.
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
        report["combined_duration_interval"] = _apply_duration_floor(
            report["duration_interval"], floor_s, list(rows)[index])
    strongest_floor = floor_s if speed_limits_rad_s is not None else -1.
    for name, unit, order, fraction, ratings, peak, floor, j in derivatives:
        demand = peak.copy()
        for _ in range(order):
            demand /= duration_s
        for row, value, limit in zip(rows.values(), demand, ratings, strict=True):
            row[f"peak_{name}_{unit}"] = float(value)
            row[f"{name}_limit_{unit}"] = float(limit)
            row[f"{name}_spare_{unit}"] = float(limit - value)
        report[f"{name}_min_duration_s"] = floor
        report[f"{name}_passes"] = duration_s >= floor
        report["combined_passes"] = report.get("combined_passes", report["moving_passes"]) and duration_s >= floor
        if floor > strongest_floor:
            report["combined_duration_interval"] = _apply_duration_floor(
                report["duration_interval"], floor, list(rows)[j], name, fraction)
            strongest_floor = floor
    if power_caps:
        outbound_power = _power_screen(report["outbound_arm_shaft"], driving_power_limit_w, braking_power_limit_w)
        report["outbound_power_screen"] = outbound_power
        report["combined_passes"] = report.get("combined_passes", report["moving_passes"]) and outbound_power["passes"]
    if curves:
        for joint, curve in curves.items():
            j = names.index(joint)
            eta = efficiencies.get(joint, (1., 1.))
            out = _motor_curve_leg(peak_moving[:, j], dq_peak[:, j]/duration_s, fractions*duration_s, *curve, margin, brakes.get(joint), eta)
            back = _motor_curve_leg(peak_return[::-1, j], -dq_peak[::-1, j]/return_s,
                                    (1.-fractions[::-1])*return_s, *curve, margin, brakes.get(joint), eta)
            rows[joint]["motor_curve"] = dict(signed_ideal_ratio=curve[0], standstill_nm=curve[1],
                    max_speed_rad_s=curve[2], at_max_speed_nm=curve[3], outbound=out, returning=back)
            if joint in efficiencies:
                rows[joint]["motor_curve"]["transmission"] = dict(driving_efficiency=eta[0], backdriving_efficiency=eta[1],
                        holding_model="ideal torque ratio at zero speed")
            if joint in brakes:
                rows[joint]["motor_curve"]["braking"] = dict(zero_speed_intercept_nm=brakes[joint][0], at_max_speed_nm=brakes[joint][1])
        report["outbound_motor_curve_passes"] = all(rows[j]["motor_curve"]["outbound"]["passes"] for j in curves)
        report["combined_passes"] = report.get("combined_passes", report["moving_passes"]) and report["outbound_motor_curve_passes"]
    if continuous_limits_nm is not None or return_payload_kg is not None or return_duration_s is not None or power_caps or derivatives or curves or max_cycle_time_s is not None:
        rms_cycle, period = _cycle_rms(u.ravel(), moving, returning, holding[0], return_hold[-1],
                                       duration_s, return_s, dwell)
        return_times = u.ravel() * return_s
        return_velocity = -(30 * u**2 * (1 - u)**2 * delta)[::-1] / return_s
        back_power = returning * return_velocity
        back_peak_power = peak_return * (-dq_peak / return_s)
        for j, row in enumerate(rows.values()):
            row["return_shaft"] = _shaft_energy(return_times, back_power[:, j], back_peak_power[:, j])
            peak = len(peak_return) - 1 - int(np.argmax(np.abs(peak_return[::-1, j])))
            required = margin * abs(float(peak_return[peak, j]))
            row.update(return_peak_required_nm=required, return_peak_time_s=float((1. - fractions[peak]) * return_s),
                       return_peak_spare_nm=float(limits[j]) - required,
                       start_dwell_holding_nm=float(holding[0, j]),
                       end_dwell_holding_nm=float(return_hold[-1, j]), cycle_rms_nm=float(rms_cycle[j]))
        return_passes = all(r["return_peak_spare_nm"] >= 0 for r in rows.values())
        cycle = dict(period_s=float(period), outbound_duration_s=duration_s, return_duration_s=return_s,
                     start_dwell_s=float(dwell[0]), end_dwell_s=float(dwell[1]),
                     outbound_payload_kg=payload_kg, return_payload_kg=returning_mass,
                     outbound_peak_passes=report["moving_passes"], return_peak_passes=return_passes,
                     passes=report["moving_passes"] and return_passes and report.get("speed_passes", True))
        if curves:
            cycle["return_motor_curve_passes"] = all(rows[j]["motor_curve"]["returning"]["passes"] for j in curves)
            cycle["passes"] = cycle["passes"] and report["outbound_motor_curve_passes"] and cycle["return_motor_curve_passes"]
        if return_s == duration_s:
            cycle["leg_duration_s"] = duration_s
        if speed_limits_rad_s is not None:
            for row, peak_speed, limit in zip(rows.values(), maximum / return_s, speeds, strict=True):
                row.update(return_peak_speed_rad_s=float(peak_speed),
                           return_speed_spare_rad_s=float(limit - peak_speed))
            cycle["outbound_speed_passes"] = report["speed_passes"]
            cycle["return_speed_passes"] = return_s >= floor_s
            cycle["passes"] = cycle["passes"] and cycle["return_speed_passes"]
        for name, unit, order, _, ratings, peak, floor, _ in derivatives:
            demand = peak.copy()
            for _ in range(order):
                demand /= return_s
            for row, value, limit in zip(rows.values(), demand, ratings, strict=True):
                row[f"return_peak_{name}_{unit}"] = float(value)
                row[f"return_{name}_spare_{unit}"] = float(limit - value)
            cycle[f"outbound_{name}_passes"] = report[f"{name}_passes"]
            cycle[f"return_{name}_passes"] = return_s >= floor
            cycle["passes"] = cycle["passes"] and report[f"{name}_passes"] and return_s >= floor
        if continuous_limits_nm is not None:
            for row, limit in zip(rows.values(), continuous, strict=True):
                required = margin * row["cycle_rms_nm"]
                row.update(cycle_required_nm=required, continuous_limit_nm=float(limit),
                           continuous_spare_nm=float(limit) - required)
            cycle["continuous_passes"] = all(r["continuous_spare_nm"] >= 0 for r in rows.values())
            cycle["passes"] = cycle["passes"] and cycle["continuous_passes"]
        back = _arm_shaft(return_times, back_power, (1. - fractions[::-1]) * return_s,
                          back_peak_power[::-1], [r["return_shaft"] for r in rows.values()])
        cycle["return_arm_shaft"] = back
        if power_caps:
            return_power = _power_screen(back, driving_power_limit_w, braking_power_limit_w)
            cycle["outbound_power_passes"] = outbound_power["passes"]
            cycle["return_power_screen"] = return_power
            cycle["passes"] = cycle["passes"] and outbound_power["passes"] and return_power["passes"]
        out = report["outbound_arm_shaft"]
        cycle["shaft_work_j"] = {
            key: out[key] + back[key] for key in ("gross_driving_work_j", "gross_braking_work_j", "net_work_j")}
        if curves:
            loss = 0.
            for joint in curves:
                row = rows[joint]
                eta = efficiencies.get(joint, (1., 1.))
                out_work = _transmission_work(row["outbound_shaft"], eta)
                back_work = _transmission_work(row["return_shaft"], eta)
                joint_loss = out_work["loss_j"] + back_work["loss_j"]
                row["motor_curve"]["mechanical_work"] = dict(outbound=out_work, returning=back_work,
                    cycle_loss_j=joint_loss, cycle_average_loss_w=joint_loss/period)
                loss += joint_loss
            if not math.isfinite(loss) or not math.isfinite(loss/period):
                raise ValueError("Nonfinite cycle transmission dissipation")
            cycle["modeled_transmission_loss"] = dict(joints=list(curves), loss_j=loss, average_w=loss/period)
        if loss_limits:
            checks = {}
            for joint, cap in loss_limits.items():
                work = rows[joint]["motor_curve"]["mechanical_work"]
                required_period = work["cycle_loss_j"] / cap
                if not math.isfinite(required_period):
                    raise ValueError("Transmission loss limit requires a nonfinite period")
                if required_period and work["cycle_loss_j"] / required_period > cap:
                    required_period = math.nextafter(required_period, math.inf)
                checks[joint] = dict(limit_w=cap, mean_w=work["cycle_average_loss_w"],
                                     spare_w=cap-work["cycle_average_loss_w"],
                                     passes=bool(work["cycle_average_loss_w"] <= cap), required_period_s=required_period)
            longest = max(check["required_period_s"] for check in checks.values())
            passed = all(check["passes"] for check in checks.values())
            cycle["transmission_loss_limits"] = dict(joints=checks, passes=passed,
                    minimum_extra_stationary_dwell_s=0. if passed else max(0., longest-period),
                    governing_joints=[j for j,c in checks.items() if c["required_period_s"] == longest and longest > 0])
            cycle["passes"] = cycle["passes"] and passed
        if max_cycle_time_s is not None:
            minimum_period = float(period)
            if loss_limits:
                minimum_period = max(minimum_period, longest)
            current_passes = bool(period <= max_cycle_time_s)
            cycle["time_budget"] = dict(limit_s=max_cycle_time_s, current_period_s=float(period),
                    current_meets_deadline=current_passes, minimum_period_for_loss_limits_s=minimum_period,
                    maximum_extra_dwell_s=max(0., max_cycle_time_s-float(period)),
                    loss_schedule_slack_s=max_cycle_time_s-minimum_period,
                    loss_schedule_feasible=minimum_period <= max_cycle_time_s)
            if loss_limits:
                energy = {}
                for joint, cap in loss_limits.items():
                    allowed = cap * max_cycle_time_s
                    if not math.isfinite(allowed):
                        raise ValueError("Nonfinite transmission loss energy allowance at cycle deadline")
                    actual = rows[joint]["motor_curve"]["mechanical_work"]["cycle_loss_j"]
                    energy[joint] = dict(allowable_loss_j=allowed, modeled_loss_j=actual,
                                         required_reduction_j=max(0., actual-allowed))
                cycle["time_budget"]["transmission_energy_at_deadline"] = energy
            cycle["passes"] = cycle["passes"] and current_passes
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
    parser.add_argument("--driving-power-limit-w", type=float,
                        help="Maximum sum of simultaneous positive output shaft powers in watts")
    parser.add_argument("--braking-power-limit-w", type=float,
                        help="Maximum magnitude of simultaneous negative output shaft powers in watts")
    parser.add_argument("--jerk-limits-rad-s3", type=float, nargs=6,
                        help="Symmetric one-sided segment jerk limits for J1 through J6 in rad/s³")
    parser.add_argument("--acceleration-limits-rad-s2", type=float, nargs=6,
                        help="Symmetric output acceleration limits for J1 through J6 in rad/s²")
    parser.add_argument("--speed-limits-rad-s", type=float, nargs=6,
                        help="Symmetric output speed ratings for J1 through J6 in rad/s")
    parser.add_argument("--continuous-limits-nm", type=float, nargs=6,
                        help="Continuous RMS output torque ratings for the loaded round trip")
    parser.add_argument("--endpoint-dwells-s", type=float, nargs=2, metavar=("START", "END"),
                        default=(0., 0.), help="Loaded holding time per endpoint in the repeated cycle")
    parser.add_argument("--compare-section", nargs=4, action="append",
                        metavar=("LINK", "HEIGHT_M", "WIDTH_M", "WALL_M"),
                        help="Compare an alternate link section, repeat for multiple links")
    parser.add_argument("--refine-peaks", action="store_true",
                        help="Evaluate inverse dynamics at estimated outbound and return torque peaks")
    parser.add_argument("--motor-curve", dest="motor_curves", nargs=5, action="append",
                        metavar=("JOINT","SIGNED_IDEAL_RATIO","ZERO_SPEED_NM","MAX_RAD_S","AT_MAX_NM"),
                        help="Two-point linear symmetric motor rating, ideal transmission, repeat per joint")
    parser.add_argument("--motor-braking-curve", dest="braking_curves", nargs=3, action="append",
                        metavar=("JOINT","ZERO_SPEED_INTERCEPT_NM","AT_MAX_NM"),
                        help="Negative mechanical power torque rating, sharing the motor curve speed range")
    parser.add_argument("--transmission-efficiency", dest="transmission_efficiencies", nargs=3, action="append",
                        metavar=("JOINT","MOTOR_TO_OUTPUT","OUTPUT_TO_MOTOR"),
                        help="Moving mechanical efficiencies in (0, 1], ideal zero-speed torque transfer")
    parser.add_argument("--mean-transmission-loss-limit-w", dest="transmission_loss_limits_w", nargs=2, action="append",
                        metavar=("JOINT","WATTS"), help="Maximum cycle-average mechanical loss of a modeled transmission")
    parser.add_argument("--max-cycle-time-s", type=float,
                        help="Upper period for both travel legs and dwells, including loss-budget dwell planning")
    parser.add_argument("--samples", type=int, default=21)
    args = parser.parse_args()
    try:
        options = vars(args)
        options["section_overrides"] = _parse_sections(options.pop("compare_section"))
        print(json.dumps(motion_screen(**options), indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
