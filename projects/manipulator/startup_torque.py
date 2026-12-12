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


def _acceleration_interval(names, gravity, inertia_column, ratings):
    """Intersect |gravity + inertia_column * alpha| <= rating across joint outputs."""
    lower, upper = {}, {}
    constant_overloads = []
    for name, g, coupling, cap in zip(names, gravity, inertia_column, ratings, strict=True):
        g, coupling, cap = map(Fraction, (g, coupling, cap))
        if coupling:
            lower[name], upper[name] = sorted(((-cap-g)/coupling, (cap-g)/coupling))
        elif abs(g) > cap:
            constant_overloads.append(name)
    lo, hi = max(lower.values(), default=None), min(upper.values(), default=None)
    feasible = not constant_overloads and (lo is None or lo <= hi)
    result = dict(feasible=feasible, static_holding_passes=all(abs(g) <= cap for g,cap in zip(gravity,ratings)),
                  minimum_rad_s2=None, maximum_rad_s2=None, constant_overloads=constant_overloads,
                  lower_limiting_joints=[name for name,v in lower.items() if v == lo],
                  upper_limiting_joints=[name for name,v in upper.items() if v == hi])
    if feasible and lo is not None:
        a, b = float(lo), float(hi)
        result["minimum_rad_s2"] = math.nextafter(a, math.inf) if a < lo else a
        result["maximum_rad_s2"] = math.nextafter(b, -math.inf) if b > hi else b
        if result["minimum_rad_s2"] > result["maximum_rad_s2"]:
            result.update(feasible=False, minimum_rad_s2=None, maximum_rad_s2=None,
                          reason="no representable acceleration inside interval")
    return result


def startup_torque(pose_rad, joint, acceleration_rad_s2, *, payload_kg=0., payload_com_m=(0.,0.,0.), ratio=None, section_overrides=None, limits_nm=None):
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
    axis = names.index(joint)
    density = get_material(arm.material_id).density_kg_m3

    def evaluate(design):
        center = transform_point(forward_kinematics(design,q).tool, local_com)
        jac = position_jacobian(design, q, point_world=center)
        column = mass_matrix(design, q, density)[:, axis] + payload_kg * (jac.T @ jac[:, axis])
        gravity = joint_torques(design, q, density) - jac.T @ (payload_kg * gravity_vector())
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
    parser.add_argument("--compare-section", nargs=4, action="append", metavar=("LINK","HEIGHT_M","WIDTH_M","WALL_M"))
    args = parser.parse_args()
    try:
        print(json.dumps(startup_torque(args.pose_rad, args.joint, args.acceleration_rad_s2,
                         payload_kg=args.payload_kg, payload_com_m=args.payload_com_m, ratio=args.ratio, limits_nm=args.limits_nm, section_overrides=_parse_sections(args.compare_section)),
                         indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
