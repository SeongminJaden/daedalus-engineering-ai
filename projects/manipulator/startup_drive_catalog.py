"""Screen named motor/gear combinations against one stock candidate's six output ratings."""
import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

from .spec import ManipulatorSpec
from .wall_sizing import minimum_holding_rating


_DIMENSIONS = ("outer_height_m", "outer_width_m", "nominal_wall_m")


def read_candidate(path, layout, length_change_m, profile_m):
    """Load a specific candidate, including a rejected stock with assessed rating witnesses."""
    path = Path(path)
    matches = []
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix.lower() == ".csv":
            for row in csv.DictReader(stream):
                if row["layout"] != layout or not row["outer_height_m"]:
                    continue
                if float(row["length_change_m"]) == length_change_m and tuple(float(row[k]) for k in _DIMENSIONS) == tuple(profile_m):
                    matches.append(json.loads(row["startup_rating_sizing_json"]))
        else:
            for group in json.load(stream)["comparisons"]:
                if group["layout"] != layout or group["length_change_m"] != length_change_m:
                    continue
                for row in group["candidates"]:
                    if tuple(row[k] for k in _DIMENSIONS) == tuple(profile_m):
                        matches.append(row["required_startup_ratings_by_joint"])
    if not matches:
        raise ValueError("No candidate matches the specified layout, length change and dimensions")
    if any(record != matches[0] for record in matches[1:]):
        raise ValueError("Matching candidate rows disagree on the sizing record")
    return matches[0]


def _number(value, name, *, positive=False):
    if (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            or value < 0 or (positive and value == 0)):
        raise ValueError(f"{name} must be finite and {'positive' if positive else 'nonnegative'}")
    return Fraction(value)


def _fields(record, required, optional=()):
    if not isinstance(record, dict) or set(required)-record.keys() or record.keys()-set(required)-set(optional):
        raise ValueError(f"Expected fields {', '.join(required)}. Optional fields: {', '.join(optional)}")


def _screen_part(part, target, speed, allowed, acceleration):
    required = ("name","ratio","output_torque_rating_nm","motor_torque_rating_nm","motor_max_speed_rad_s","blocked_output_transfer_factor")
    _fields(part,required,("input_inertia_kg_m2","output_speed_rating_rad_s"))
    name = part["name"]
    if not isinstance(name,str) or not name.strip():
        raise ValueError("Each drive needs a nonempty name")
    ratio = _number(part["ratio"],"ratio",positive=True)
    transfer = _number(part["blocked_output_transfer_factor"],"blocked_output_transfer_factor",positive=True)
    if transfer > 1:
        raise ValueError("Blocked output transfer factor must be at most one")
    gearbox_rating = _number(part["output_torque_rating_nm"],"output_torque_rating_nm")
    motor_rating = _number(part["motor_torque_rating_nm"],"motor_torque_rating_nm")
    motor_speed = _number(part["motor_max_speed_rad_s"],"motor_max_speed_rad_s")
    if ("input_inertia_kg_m2" in part) != (acceleration is not None):
        raise ValueError("Input inertia on each drive and a joint acceleration bound must be supplied together")
    rotor = (_number(part["input_inertia_kg_m2"],"input_inertia_kg_m2")*ratio*acceleration
             if acceleration is not None else Fraction(0))
    shaft_torque = target/(ratio*transfer) + rotor
    shaft_speed = ratio*speed
    checks = dict(compatible_ratio=allowed is None or ratio in allowed, gearbox_output_torque=gearbox_rating>=target,
                  motor_startup_torque=motor_rating>=shaft_torque, motor_speed=motor_speed>=shaft_speed)
    if "output_speed_rating_rad_s" in part:
        checks["gearbox_output_speed"] = _number(part["output_speed_rating_rad_s"],"output_speed_rating_rad_s")>=speed
    return dict(name=name,ratio=float(ratio),passes=all(checks.values()),checks=checks,
                required_motor_torque_nm=minimum_holding_rating(shaft_torque,0.),
                motor_torque_headroom_nm=float(motor_rating-shaft_torque),
                required_motor_speed_rad_s=minimum_holding_rating(shaft_speed,0.),
                motor_speed_headroom_rad_s=float(motor_speed-shaft_speed),gearbox_output_headroom_nm=float(gearbox_rating-target),
                input_inertial_torque_bound_nm=float(rotor) if acceleration is not None else None)


def screen_catalog(sizing, catalog):
    """Return every candidate's separate torque, speed and ratio verdicts, without ranking tied parts."""
    names = [joint.name for joint in ManipulatorSpec().joints()]
    if not isinstance(sizing,dict) or sizing.get("status") != "assessed" or set(sizing.get("joints",{})) != set(names):
        raise ValueError("A complete, assessed six-axis startup rating record is required")
    _fields(catalog,("axes",))
    if not isinstance(catalog["axes"],dict) or set(catalog["axes"]) != set(names):
        raise ValueError("Drive catalog must specify all six axes of the sizing record")
    results = {}
    for axis in names:
        settings = catalog["axes"][axis]
        _fields(settings,("required_output_speed_rad_s","drives"),("allowed_ratios","maximum_abs_startup_acceleration_rad_s2"))
        speed = _number(settings["required_output_speed_rad_s"],"required_output_speed_rad_s")
        acceleration = None
        if "maximum_abs_startup_acceleration_rad_s2" in settings:
            acceleration = _number(settings["maximum_abs_startup_acceleration_rad_s2"],"maximum_abs_startup_acceleration_rad_s2")
        allowed = None
        if "allowed_ratios" in settings:
            ratios = settings["allowed_ratios"]
            if not isinstance(ratios,list) or not ratios:
                raise ValueError("allowed_ratios requires a nonempty list")
            allowed = {_number(r,"allowed ratio",positive=True) for r in ratios}
        if not isinstance(settings["drives"],list):
            raise ValueError("drives must be a list of named combinations")
        record = sizing["joints"][axis]
        target = _number(record["required_installed_rating_nm"],"required_installed_rating_nm")
        # A governing output on another axis can still witness this axis accelerating.
        if acceleration is not None:
            known = [abs(combo["accelerations_rad_s2"][axis]) for other in sizing["joints"].values()
                     for combo in (other.get("witness") or {}).get("governing_combinations",())
                     if axis in combo["accelerations_rad_s2"]]
            if any(_number(v,"witness acceleration")>acceleration for v in known):
                raise ValueError(f"Acceleration bound on {axis} is below a recorded startup witness")
        parts = [_screen_part(p,target,speed,allowed,acceleration) for p in settings["drives"]]
        if len({p["name"] for p in parts}) != len(parts):
            raise ValueError(f"Repeated drive name on {axis}")
        viable = [p["name"] for p in parts if p["passes"]]
        results[axis] = dict(required_installed_rating_nm=float(target),required_output_speed_rad_s=float(speed),
                             startup_witness=record.get("witness"),passing_drives=viable,drives=parts)
    return dict(all_axes_have_passing_drive=all(r["passing_drives"] for r in results.values()),axes=results)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("catalog",type=Path)
    parser.add_argument("--layout",required=True)
    parser.add_argument("--length-change-m",type=float,required=True)
    parser.add_argument("--profile-m",type=float,nargs=3,required=True,metavar=("HEIGHT","WIDTH","WALL"))
    args = parser.parse_args(argv)
    try:
        sizing = read_candidate(args.report,args.layout,args.length_change_m,args.profile_m)
        result = screen_catalog(sizing,json.loads(args.catalog.read_text(encoding="utf-8")))
        result["source_candidate"] = dict(layout=args.layout,length_change_m=args.length_change_m,**dict(zip(_DIMENSIONS,args.profile_m)))
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,KeyError,ValueError,TypeError,OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
