"""Compare discrete gearboxes for one actuated joint against common-stock requirements."""
import argparse
import json

from .payload_scenarios import add_scenario_arguments, compare_scenarios, parse_scenario_arguments


def compare_gearboxes(scenarios, *, joint, gearboxes, motor_rating_nm, joint_speed_rad_s,
                      motor_limit_rad_s, **stock_options):
    """Compare labeled signed reductions and blocked torque factors with the same motor."""
    if not 1 <= len(gearboxes) <= 8:
        raise ValueError("Specify one to eight gearbox options")
    if any(not isinstance(row, (list, tuple)) or len(row) != 3 for row in gearboxes):
        raise ValueError("Each gearbox requires a name, signed reduction and blocked torque factor")
    names = [row[0] for row in gearboxes]
    if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
        raise ValueError("Gearbox option names must be unique and nonempty")
    options = []
    for name, ratio, factor in gearboxes:
        result = compare_scenarios(scenarios, static_drives=[(joint, ratio, factor)],
                    motor_standstill_ratings=[(joint, motor_rating_nm)],
                    motor_speed_checks=[(joint, joint_speed_rad_s, motor_limit_rad_s)], **stock_options)
        speed = result["scope"]["drive_speed_checks"][joint]
        drive = result["scope"]["rated_static_drives"][joint]
        gain = abs(drive["signed_reduction"] * drive["static_torque_factor"])
        rating = drive["continuous_standstill_rating_nm"]
        stocks = []
        for row in result["candidates"]:
            reduction = row["minimum_reductions"][joint]
            demand = reduction["required_joint_nm"] / gain
            stocks.append(dict(upper_wall_m=row["upper_wall_m"], forearm_wall_m=row["forearm_wall_m"],
                               required_motor_nm=demand, spare_motor_nm=rating-demand,
                               holding_passes=demand <= rating, governing_witness=reduction["governing_witness"],
                               failed_scenarios=row["failed_scenarios"],
                               passes=not row["failed_scenarios"] and speed["passes"]))
        selected = result["selected"]
        selected_stock = None if selected is None else {k:selected[k] for k in (
                "upper_wall_m", "forearm_wall_m", "arm_link_mass_kg", "worst_displacement_m")}
        options.append(dict(name=name, **drive, speed=speed, stocks=stocks,
                            common_count=result["common_count"], selected_stock=selected_stock))
    return dict(joint=joint, scenarios=result["scenarios"], selection_objective=result["scope"]["selection_objective"],
                feasible_options=[opt["name"] for opt in options if opt["common_count"]], options=options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_scenario_arguments(parser)
    parser.add_argument("--joint", required=True)
    parser.add_argument("--gearbox", dest="gearboxes", required=True, action="append", nargs=3,
                        metavar=("NAME","SIGNED_RATIO","BLOCKED_FACTOR"))
    parser.add_argument("--motor-rating-nm", required=True, type=float)
    parser.add_argument("--joint-speed-rad-s", required=True, type=float)
    parser.add_argument("--motor-limit-rad-s", required=True, type=float)
    args = parser.parse_args()
    try:
        cases = parse_scenario_arguments(args)
        print(json.dumps(compare_gearboxes(cases, **vars(args)), indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
