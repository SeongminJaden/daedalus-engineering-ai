"""Compare discrete gearboxes for one actuated joint against common-stock requirements."""
import argparse
import json
import math

import numpy as np

from core.assembly.frames import transform_point
from core.assembly.kinematics import forward_kinematics, position_jacobian
from .arm import build_arm
from .payload_scenarios import add_scenario_arguments, compare_scenarios, parse_scenario_arguments, select_common_stock


def _allowable_span(sine_bound, tolerance, forward):
    # beta ranges from zero to one full turn; the centered error is monotone.
    cap = 4 * math.asin(min(1., sine_bound))
    if forward(cap) <= tolerance:
        return cap
    # Keep a rounded inverse reusable in the forward screen, including near
    # saturation where the inverse sine is poorly conditioned.
    lo, hi = 0., cap
    while math.nextafter(lo, hi) < hi:
        mid = lo + (hi-lo)/2
        if forward(mid) <= tolerance:
            lo = mid
        else:
            hi = mid
    return lo


def pointing_excursion(full_span, axis_sine):
    return 2 * math.asin(math.sin(full_span/4) * axis_sine)


def _backlash_error(joint, poses, full_span, limit, tcp_m=(0.,0.,0.), pointing=None):
    arm = build_arm()
    index = [j.name for j in arm.actuated_joints()].index(joint)
    radii, sines = {}, {}
    for name, angles in poses.items():
        # Upstream rigid motion and rotation about this axis preserve both
        # the point-to-axis distance and the angle between the two axes.
        relative = [0.] * (index+1) + list(angles[index+1:])
        frame = forward_kinematics(arm, relative)
        if limit is not None:
            point = transform_point(frame.tool, tcp_m)
            radii[name] = math.hypot(*position_jacobian(arm, relative, point_world=point)[:,index])
        if pointing is not None:
            direction = frame.tool[:3,:3] @ pointing[0]
            sines[name] = min(1., math.hypot(*np.cross(frame.joint_axes[joint], direction)))
    result = dict(full_span_rad=full_span, max_angle_from_center_rad=full_span/2, passes=True)
    bounds = {}
    if radii:
        pose = max(radii, key=radii.get)
        radius = radii[pose]
        def position_error(span):
            return 2 * (radius * math.sin(span/4))

        error = position_error(full_span)
        bound = _allowable_span((limit/radius)/2, limit, position_error) if radius else math.tau
        bounds["position"] = dict(max_full_span_rad=bound, governing_pose=pose, joints_rad=poses[pose])
        if not math.isfinite(error):
            raise ValueError("Unrepresentable tool-point backlash displacement")
        result.update(tcp_tool_local_m=list(tcp_m), radius_m=radii[pose], centered_tool_error_m=error,
                      allowable_m=limit, spare_m=limit-error, position_passes=error <= limit, passes=error <= limit,
                      governing_pose=pose, joints_rad=poses[pose])
    if sines:
        pose = max(sines, key=sines.get)
        sensitivity = sines[pose]
        def axis_error(span):
            return pointing_excursion(span, sensitivity)

        error = axis_error(full_span)
        cap = pointing[1]
        bound = _allowable_span(math.sin(cap/2)/sensitivity, cap, axis_error) if sensitivity else math.tau
        bounds["pointing"] = dict(max_full_span_rad=bound, governing_pose=pose, joints_rad=poses[pose])
        result["pointing"] = dict(tool_local_direction=pointing[0], axis_sine=sensitivity, centered_axis_error_rad=error,
                                  allowable_rad=cap, spare_rad=cap-error, passes=error <= cap,
                                  governing_pose=pose, joints_rad=poses[pose])
        result["passes"] = result["passes"] and error <= cap
    maximum = min(check["max_full_span_rad"] for check in bounds.values())
    result["allowable_backlash"] = dict(max_full_span_rad=maximum, spare_full_span_rad=maximum-full_span,
            governing_checks=[name for name, check in bounds.items() if check["max_full_span_rad"] == maximum]
            if maximum < math.tau else [], checks=bounds, model_max_full_span_rad=math.tau)
    return result


def _selected_holding_ratings(stock, motor_rating):
    """Compare dimensionless standstill utilization on each rated shaft."""
    checks = dict(motor_shaft=dict(required_nm=stock["required_motor_nm"], rating_nm=motor_rating,
                                   governing_witness=stock["governing_witness"]))
    if "gearbox_output_holding" in stock:
        checks["gearbox_output"] = dict(stock["gearbox_output_holding"])
    for direction, check in stock.get("directional_output_holding", {}).items():
        checks["gearbox_output_" + direction] = dict(check)
    for check in checks.values():
        rating = check["rating_nm"]
        check["utilization"] = check["required_nm"] / rating if rating else None
    peak = max(check["utilization"] for check in checks.values() if check["utilization"] is not None)
    return dict(checks=checks, peak_utilization=peak,
                governing_checks=[name for name, check in checks.items() if check["utilization"] == peak])


def compare_gearboxes(scenarios, *, joint, gearboxes, motor_rating_nm, joint_speed_rad_s,
                      motor_limit_rad_s, gearbox_output_ratings=None, gearbox_directional_ratings=None,
                      gearbox_backlash_checks=None, backlash_tcp_m=(0.,0.,0.), gearbox_pointing_checks=None, **stock_options):
    """Compare labeled signed reductions and blocked torque factors with the same motor."""
    if not 1 <= len(gearboxes) <= 8:
        raise ValueError("Specify one to eight gearbox options")
    if any(not isinstance(row, (list, tuple)) or len(row) != 3 for row in gearboxes):
        raise ValueError("Each gearbox requires a name, signed reduction and blocked torque factor")
    names = [row[0] for row in gearboxes]
    if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
        raise ValueError("Gearbox option names must be unique and nonempty")
    output_ratings = {}
    for name, value in gearbox_output_ratings or ():
        limit = float(value)
        if name not in names or name in output_ratings or not math.isfinite(limit) or limit <= 0:
            raise ValueError("Output rating requires a unique catalog gearbox and a positive finite torque")
        output_ratings[name] = limit
    directional = {}
    for name, positive, negative in gearbox_directional_ratings or ():
        limits = (float(positive), float(negative))
        if name not in names or name in directional or any(not math.isfinite(v) or v < 0 for v in limits):
            raise ValueError("Directional ratings require a unique named gearbox and finite nonnegative magnitudes")
        directional[name] = limits
    if (not isinstance(backlash_tcp_m,(list,tuple)) or len(backlash_tcp_m) != 3
            or any(type(v) not in (int,float) or not math.isfinite(v) for v in backlash_tcp_m)):
        raise ValueError("Backlash TCP requires three finite tool-local coordinates in metres")
    backlash = {}
    for name, full_span, allowed in gearbox_backlash_checks or ():
        full_span, allowed = float(full_span), float(allowed)
        if (name not in names or name in backlash or not 0 <= full_span <= math.tau
                or not math.isfinite(allowed) or allowed < 0):
            raise ValueError("Backlash requires a unique gearbox, full span in [0, 2π] rad and finite nonnegative tool error")
        backlash[name] = (full_span, allowed)
    pointing = {}
    for name, span, x, y, z, cap in gearbox_pointing_checks or ():
        span, cap = float(span), float(cap)
        direction = [float(v) for v in (x,y,z)]
        scale = max(abs(v) for v in direction)
        if (name not in names or name in pointing or not 0 <= span <= math.tau or not 0 <= cap <= math.pi
                or not all(math.isfinite(v) for v in direction) or not scale):
            raise ValueError("Pointing requires a unique gearbox, valid full span, nonzero finite axis and limit in [0, π]")
        if name in backlash and span != backlash[name][0]:
            raise ValueError("Position and pointing must use the same gearbox backlash span")
        scaled = [v/scale for v in direction]
        length = math.hypot(*scaled)
        pointing[name] = ([v/length for v in scaled], cap)
        backlash.setdefault(name, (span, None))
    options = []
    for name, ratio, factor in gearboxes:
        result = compare_scenarios(scenarios, report_signed_drive_torques=name in directional, static_drives=[(joint, ratio, factor)],
                    motor_standstill_ratings=[(joint, motor_rating_nm)],
                    motor_speed_checks=[(joint, joint_speed_rad_s, motor_limit_rad_s)], **stock_options)
        speed = result["scope"]["drive_speed_checks"][joint]
        drive = result["scope"]["rated_static_drives"][joint]
        gain = abs(drive["signed_reduction"] * drive["static_torque_factor"])
        rating = drive["continuous_standstill_rating_nm"]
        play = _backlash_error(joint, result["scope"]["poses_rad"], *backlash[name], tcp_m=backlash_tcp_m,
                               pointing=pointing.get(name)) if name in backlash else None
        stocks = []
        eligible = []
        limit = output_ratings.get(name)
        for row in result["candidates"]:
            reduction = row["minimum_reductions"][joint]
            output = reduction["required_joint_nm"]
            demand = output / gain
            stock = dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                               required_motor_nm=demand, spare_motor_nm=rating-demand,
                               holding_passes=demand <= rating, governing_witness=reduction["governing_witness"],
                               failed_scenarios=row["failed_scenarios"],
                               passes=not row["failed_scenarios"] and speed["passes"])
            if limit is not None:
                stock["gearbox_output_holding"] = dict(required_nm=output, rating_nm=limit,
                        spare_nm=limit-output, passes=output <= limit, governing_witness=reduction["governing_witness"])
                stock["passes"] = stock["passes"] and output <= limit
            if name in directional:
                extrema = row["signed_output_torques_nm"][joint]
                checks = {}
                for direction, key, sign, cap in (
                        ("positive","max",1,directional[name][0]), ("negative","min",-1,directional[name][1])):
                    peak = sign * extrema[key]
                    required = max(0., peak) * result["scope"]["torque_margin"]
                    checks[direction] = dict(signed_peak_nm=extrema[key] if peak > 0 else 0.,
                            required_nm=required, rating_nm=cap, spare_nm=cap-required, passes=required <= cap,
                            governing_witness=extrema[key+"_witness"] if peak > 0 else None)
                stock["directional_output_holding"] = checks
                stock["passes"] = stock["passes"] and all(check["passes"] for check in checks.values())
            if play is not None:
                stock["passes"] = stock["passes"] and play["passes"]
            if "payload_tolerance" in row:
                stock["payload_tolerance"] = row["payload_tolerance"]
                stock["passes"] = stock["passes"] and row["payload_tolerance"] is not None
            stocks.append(stock)
            if stock["passes"]:
                eligible.append(row)
        selected = select_common_stock(eligible, result["scope"]["selection_objective"])
        selected_stock = None if selected is None else {k:selected[k] for k in (
                "upper_wall_m", "forearm_wall_m", "arm_link_mass_kg", "worst_displacement_m")}
        if selected_stock is not None:
            picked = next(stock for stock in stocks if stock["upper_wall_m"] == selected["upper_wall_m"]
                          and stock["forearm_wall_m"] == selected["forearm_wall_m"])
            holding = _selected_holding_ratings(picked, rating)
            selected_stock["holding_rating_comparison"] = holding
            speed_use = speed["required_motor_rad_s"] / speed["motor_limit_rad_s"]
            utilizations = dict(standstill_holding=holding["peak_utilization"], kinematic_speed=speed_use)
            peak = max(utilizations.values())
            selected_stock["independent_rating_checks"] = dict(
                utilizations=utilizations, governing_checks=[k for k, v in utilizations.items() if v == peak],
                motor_speed_spare_rad_s=speed["motor_limit_rad_s"] - speed["required_motor_rad_s"])
        if selected_stock is not None and "payload_tolerance" in selected:
            selected_stock["payload_tolerance"] = selected["payload_tolerance"]
        options.append(dict(name=name, **drive, speed=speed, stocks=stocks,
                            common_count=len(eligible), selected_stock=selected_stock))
        if play is not None:
            options[-1]["backlash"] = play
    return dict(joint=joint, scenarios=result["scenarios"], selection_objective=result["scope"]["selection_objective"],
                feasible_options=[opt["name"] for opt in options if opt["common_count"]], options=options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_scenario_arguments(parser)
    parser.add_argument("--joint", required=True)
    parser.add_argument("--gearbox", dest="gearboxes", required=True, action="append", nargs=3,
                        metavar=("NAME","SIGNED_RATIO","BLOCKED_FACTOR"))
    parser.add_argument("--gearbox-output-rating-nm", dest="gearbox_output_ratings", action="append", nargs=2,
                        metavar=("NAME","NM"), help="Optional output shaft holding torque rating for a named gearbox")
    parser.add_argument("--gearbox-directional-rating-nm", dest="gearbox_directional_ratings", action="append", nargs=3,
                        metavar=("NAME","POSITIVE_NM","NEGATIVE_NM"),
                        help="Output holding ratings as magnitudes for each sign of the modeled joint axis")
    parser.add_argument("--gearbox-backlash", dest="gearbox_backlash_checks", action="append", nargs=3,
                        metavar=("NAME","FULL_SPAN_RAD","MAX_TOOL_ERROR_M"),
                        help="Symmetric total output free play and allowable tool-origin displacement from center")
    parser.add_argument("--gearbox-pointing", dest="gearbox_pointing_checks", action="append", nargs=6,
                        metavar=("NAME","FULL_SPAN_RAD","UX","UY","UZ","MAX_ERROR_RAD"),
                        help="Output free play and centered angular error limit for a specified tool-local axis")
    parser.add_argument("--backlash-tcp-m", nargs=3, type=float, default=(0.,0.,0.), metavar=("X","Y","Z"),
                        help="Point for the backlash check, in tool-frame metres, shared by all gearbox options")
    parser.add_argument("--motor-rating-nm", required=True, type=float)
    parser.add_argument("--joint-speed-rad-s", required=True, type=float)
    parser.add_argument("--motor-limit-rad-s", required=True, type=float)
    args = parser.parse_args()
    try:
        cases = parse_scenario_arguments(args)
        print(json.dumps(compare_gearboxes(cases, **vars(args)), indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
