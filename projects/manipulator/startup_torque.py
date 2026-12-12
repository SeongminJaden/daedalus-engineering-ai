"""Single-axis, zero-speed acceleration of the rigid six-axis arm."""
import argparse
from fractions import Fraction
import json
import math

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian, transform_point
from core.materials import get_material
from physics.dynamics.actuator import reflected_inertia_kg_m2
from physics.dynamics.equations import mass_matrix
from .arm import build_arm, starting_sections
from .payload import _parse_sections, _section_changes
from .wall_sizing import minimum_holding_rating


def _rated_interval(names, bias, slopes, ratings, unit, *, nonnegative=False):
    """Intersect the affine output torque limits on one scalar parameter."""
    lower, upper = {}, {}
    constant_overloads = []
    for name, base, slope, cap in zip(names, bias, slopes, ratings, strict=True):
        base, slope, cap = map(Fraction, (base, slope, cap))
        if slope:
            lower[name], upper[name] = sorted(((-cap-base)/slope, (cap-base)/slope))
        elif abs(base) > cap:
            constant_overloads.append(name)
    lo, hi = max(lower.values(), default=None), min(upper.values(), default=None)
    if nonnegative:
        lo = max(0, lo) if lo is not None else 0
    feasible = not constant_overloads and (hi is None or lo <= hi)
    low_key, high_key = "minimum_"+unit, "maximum_"+unit
    result = dict(feasible=feasible, constant_overloads=constant_overloads,
                  lower_limiting_joints=[name for name,v in lower.items() if v == lo],
                  upper_limiting_joints=[name for name,v in upper.items() if v == hi])
    result[low_key] = result[high_key] = None
    if feasible and lo is not None:
        a = float(lo)
        result[low_key] = math.nextafter(a, math.inf) if a < lo else a
    if feasible and hi is not None:
        b = float(hi)
        result[high_key] = math.nextafter(b, -math.inf) if b > hi else b
        if result[low_key] > result[high_key]:
            result.update(feasible=False, reason="no representable value inside interval")
            result[low_key] = result[high_key] = None
    return result


def _acceleration_interval(names, gravity, inertia_column, ratings):
    result = _rated_interval(names, gravity, inertia_column, ratings, "rad_s2")
    result["static_holding_passes"] = all(abs(g) <= cap for g,cap in zip(gravity,ratings))
    return result


def _size_output_ratings(names, gravity, column, acceleration_range, reserve, ratings):
    rows = {}
    for i, name in enumerate(names):
        g, c = Fraction(gravity[i]), Fraction(column[i])
        torques = {float(a):g+c*Fraction(a) for a in acceleration_range}
        governing = max(torques, key=lambda a:abs(torques[a]))
        demand = abs(torques[governing])
        required = minimum_holding_rating(demand, reserve)
        rating = None if ratings is None else float(ratings[i])
        rows[name] = dict(minimum_rating_nm=required, peak_nm=float(demand),
                          governing_accelerations_rad_s2=[a for a,t in torques.items() if abs(t) == demand],
                          signed_endpoint_torques_nm=[float(torques[float(a)]) for a in acceleration_range],
                          current_rating_nm=rating, upgrade_nm=None if rating is None else max(0.,required-rating),
                          passes=None if rating is None else rating >= required)
    return dict(acceleration_range_rad_s2=list(acceleration_range), reserve_fraction=reserve, joints=rows,
                current_ratings_pass=None if ratings is None else all(row["passes"] for row in rows.values()))


def startup_torque(pose_rad, joint, acceleration_rad_s2, *, payload_kg=0., payload_com_m=(0.,0.,0.), ratio=None, section_overrides=None, limits_nm=None,
                   acceleration_range_rad_s2=None, rating_reserve=0.):
    sections = starting_sections()
    arm = build_arm(sections)
    names = [j.name for j in arm.actuated_joints()]
    q = np.asarray(pose_rad, dtype=float)
    if q.shape != (len(names),) or not np.isfinite(q).all() or not arm.within_limits(q, tol=0):
        raise ValueError("Expected six finite joint angles within limits")
    if joint not in names or not math.isfinite(acceleration_rad_s2):
        raise ValueError("Supply one actuated joint and a finite signed acceleration")
    if not math.isfinite(payload_kg) or payload_kg < 0 or (ratio is not None and (not math.isfinite(ratio) or ratio < 1)):
        raise ValueError("Payload must be finite and nonnegative; reduction magnitude must be finite and at least one")
    local_com = np.asarray(payload_com_m, dtype=float)
    if local_com.shape != (3,) or not np.isfinite(local_com).all():
        raise ValueError("Supply three finite tool-local payload center coordinates in metres")
    ratings = None if limits_nm is None else np.asarray(limits_nm, dtype=float)
    if ratings is not None and (ratings.shape != (len(names),) or not np.isfinite(ratings).all() or (ratings < 0).any()):
        raise ValueError("Supply six finite nonnegative joint output limits in N m")
    if acceleration_range_rad_s2 is not None:
        span = np.asarray(acceleration_range_rad_s2, dtype=float)
        if span.shape != (2,) or not np.isfinite(span).all() or span[0] > span[1]:
            raise ValueError("Expected two finite acceleration endpoints in ascending order")
    if not math.isfinite(rating_reserve) or not 0 <= rating_reserve < 1 or (rating_reserve and acceleration_range_rad_s2 is None):
        raise ValueError("Rating reserve must be in [0,1) and needs an acceleration range")
    axis = names.index(joint)
    density = get_material(arm.material_id).density_kg_m3

    def evaluate(design):
        center = transform_point(forward_kinematics(design,q).tool, local_com)
        jac = position_jacobian(design, q, point_world=center)
        arm_column = mass_matrix(design, q, density)[:, axis]
        unit_column = jac.T @ jac[:, axis]
        arm_gravity = joint_torques(design, q, density)
        unit_gravity = -jac.T @ gravity_vector()
        column = arm_column + payload_kg * unit_column
        gravity = arm_gravity + payload_kg * unit_gravity
        dynamic = column * acceleration_rad_s2
        total = gravity + dynamic
        if not all(np.isfinite(v).all() for v in (column,gravity,dynamic,total)):
            raise ValueError("Startup case produced a nonfinite inertia or torque")
        result = dict(payload_com_world_m=center.tolist(), joint_load_inertia_kg_m2=float(column[axis]), joints={
            name:dict(gravity_nm=float(g), acceleration_nm=float(d), required_output_nm=float(t))
            for name,g,d,t in zip(names, gravity, dynamic, total, strict=True)})
        if ratings is not None:
            interval = _acceleration_interval(names, gravity, column, ratings)
            lo, hi = interval["minimum_rad_s2"], interval["maximum_rad_s2"]
            interval["requested_passes"] = bool(interval["feasible"] and (lo is None or lo <= acceleration_rad_s2)
                                                and (hi is None or acceleration_rad_s2 <= hi))
            result["acceleration_interval"] = interval
            mass_span = _rated_interval(names, arm_gravity + acceleration_rad_s2*arm_column,
                                        unit_gravity + acceleration_rad_s2*unit_column, ratings, "kg", nonnegative=True)
            low_mass, high_mass = mass_span["minimum_kg"], mass_span["maximum_kg"]
            mass_span["requested_passes"] = bool(mass_span["feasible"] and low_mass <= payload_kg
                                                 and (high_mass is None or payload_kg <= high_mass))
            result["payload_interval"] = mass_span
        if acceleration_range_rad_s2 is not None:
            result["output_rating_sizing"] = _size_output_ratings(names, gravity, column, span, rating_reserve, ratings)
        if ratio is not None:
            result["motor_reflected_load_inertia_kg_m2"] = reflected_inertia_kg_m2(float(column[axis]),ratio)
        return result

    baseline = evaluate(arm)
    report = dict(pose_rad=q.tolist(), accelerating_joint=joint, acceleration_rad_s2=acceleration_rad_s2,
                  payload_kg=payload_kg, payload_com_m=local_com.tolist(), reduction_magnitude=ratio, baseline=baseline)
    if ratings is not None:
        report["output_limits_nm"] = dict(zip(names, ratings.tolist()))
    if section_overrides is not None:
        report["sections"] = _section_changes(sections, section_overrides)
        candidate = evaluate(build_arm(sections | section_overrides))
        report["candidate"] = candidate
        report["delta_required_output_nm"] = {name:candidate["joints"][name]["required_output_nm"]
                                             - baseline["joints"][name]["required_output_nm"] for name in names}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose-rad", type=float, nargs=6, required=True)
    parser.add_argument("--joint", required=True)
    parser.add_argument("--acceleration-rad-s2", required=True, type=float)
    parser.add_argument("--payload-kg", type=float, default=0.)
    parser.add_argument("--payload-com-m", type=float, nargs=3, default=(0.,0.,0.), metavar=("X","Y","Z"),
                        help="Point payload center relative to the rigid tool frame in metres")
    parser.add_argument("--ratio", type=float, help="Ideal motor-to-joint reduction magnitude on the accelerating axis")
    parser.add_argument("--limits-nm", nargs=6, type=float, help="Symmetric joint output ratings, J1 through J6")
    parser.add_argument("--size-acceleration-range", type=float, nargs=2, metavar=("MIN","MAX"),
                        help="Size symmetric joint output ratings over this signed interval in rad/s²")
    parser.add_argument("--rating-reserve", type=float, default=0., help="Fraction of rated torque to leave unused")
    parser.add_argument("--compare-section", nargs=4, action="append", metavar=("LINK","HEIGHT_M","WIDTH_M","WALL_M"))
    args = parser.parse_args()
    try:
        print(json.dumps(startup_torque(args.pose_rad, args.joint, args.acceleration_rad_s2,
                         payload_kg=args.payload_kg, payload_com_m=args.payload_com_m, ratio=args.ratio,
                         acceleration_range_rad_s2=args.size_acceleration_range, rating_reserve=args.rating_reserve, limits_nm=args.limits_nm, section_overrides=_parse_sections(args.compare_section)),
                         indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
