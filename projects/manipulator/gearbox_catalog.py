"""Compare discrete gearboxes for one actuated joint against common-stock requirements."""
import argparse
import json
import math

from core.assembly.frames import transform_point
from core.assembly.kinematics import forward_kinematics, position_jacobian
from .arm import build_arm
from .payload_scenarios import add_scenario_arguments, compare_scenarios, parse_scenario_arguments, select_common_stock


def _backlash_error(joint, poses, full_span, limit, tcp_m=(0.,0.,0.)):
    # The translational Jacobian column of a revolute joint has magnitude
    # equal to the distance between the axis and the specified tool point.
    arm = build_arm()
    index = [j.name for j in arm.actuated_joints()].index(joint)
    radii = {}
    for name, angles in poses.items():
        # Rigid upstream motion and rotation about this axis preserve radius.
        # Removing them avoids world-frame cancellation for coaxial points.
        relative = [0.] * (index+1) + list(angles[index+1:])
        point = transform_point(forward_kinematics(arm, relative).tool, tcp_m)
        radii[name] = math.hypot(*position_jacobian(arm, relative, point_world=point)[:,index])
    pose = max(radii, key=radii.get)
    error = 2 * radii[pose] * math.sin(full_span/4)
    if not math.isfinite(error):
        raise ValueError("Unrepresentable tool-point backlash displacement")
    return dict(tcp_tool_local_m=list(tcp_m), full_span_rad=full_span, max_angle_from_center_rad=full_span/2,
                radius_m=radii[pose], centered_tool_error_m=error, allowable_m=limit, spare_m=limit-error,
                passes=error <= limit, governing_pose=pose, joints_rad=poses[pose])


def compare_gearboxes(scenarios, *, joint, gearboxes, motor_rating_nm, joint_speed_rad_s,
                      motor_limit_rad_s, gearbox_output_ratings=None, gearbox_directional_ratings=None,
                      gearbox_backlash_checks=None, backlash_tcp_m=(0.,0.,0.), **stock_options):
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
    options = []
    for name, ratio, factor in gearboxes:
        result = compare_scenarios(scenarios, report_signed_drive_torques=name in directional, static_drives=[(joint, ratio, factor)],
                    motor_standstill_ratings=[(joint, motor_rating_nm)],
                    motor_speed_checks=[(joint, joint_speed_rad_s, motor_limit_rad_s)], **stock_options)
        speed = result["scope"]["drive_speed_checks"][joint]
        drive = result["scope"]["rated_static_drives"][joint]
        gain = abs(drive["signed_reduction"] * drive["static_torque_factor"])
        rating = drive["continuous_standstill_rating_nm"]
        play = _backlash_error(joint, result["scope"]["poses_rad"], *backlash[name], tcp_m=backlash_tcp_m) if name in backlash else None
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
            stocks.append(stock)
            if stock["passes"]:
                eligible.append(row)
        selected = select_common_stock(eligible, result["scope"]["selection_objective"])
        selected_stock = None if selected is None else {k:selected[k] for k in (
                "upper_wall_m", "forearm_wall_m", "arm_link_mass_kg", "worst_displacement_m")}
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
