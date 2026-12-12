"""Single-axis, zero-speed acceleration of the rigid six-axis arm."""
import argparse
import json
import math

import numpy as np

from core.assembly import gravity_vector, joint_torques, position_jacobian
from core.materials import get_material
from physics.dynamics.actuator import reflected_inertia_kg_m2
from physics.dynamics.equations import mass_matrix
from .arm import build_arm, starting_sections
from .payload import _parse_sections, _section_changes


def startup_torque(pose_rad, joint, acceleration_rad_s2, *, payload_kg=0., ratio=None, section_overrides=None):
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
    axis = names.index(joint)
    density = get_material(arm.material_id).density_kg_m3

    def evaluate(design):
        jac = position_jacobian(design, q)
        column = mass_matrix(design, q, density)[:, axis] + payload_kg * (jac.T @ jac[:, axis])
        gravity = joint_torques(design, q, density, tip_force_n=payload_kg*gravity_vector())
        dynamic = column * acceleration_rad_s2
        total = gravity + dynamic
        if not all(np.isfinite(v).all() for v in (column,gravity,dynamic,total)):
            raise ValueError("Startup case produced a nonfinite inertia or torque")
        result = dict(joint_load_inertia_kg_m2=float(column[axis]), joints={
            name:dict(gravity_nm=float(g), acceleration_nm=float(d), required_output_nm=float(t))
            for name,g,d,t in zip(names, gravity, dynamic, total, strict=True)})
        if ratio is not None:
            result["motor_reflected_load_inertia_kg_m2"] = reflected_inertia_kg_m2(float(column[axis]),ratio)
        return result

    baseline = evaluate(arm)
    report = dict(pose_rad=q.tolist(), accelerating_joint=joint, acceleration_rad_s2=acceleration_rad_s2,
                  payload_kg=payload_kg, reduction_magnitude=ratio, baseline=baseline)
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
    parser.add_argument("--ratio", type=float, help="Ideal motor-to-joint reduction magnitude on the accelerating axis")
    parser.add_argument("--compare-section", nargs=4, action="append", metavar=("LINK","HEIGHT_M","WIDTH_M","WALL_M"))
    args = parser.parse_args()
    try:
        print(json.dumps(startup_torque(args.pose_rad, args.joint, args.acceleration_rad_s2,
                         payload_kg=args.payload_kg, ratio=args.ratio, section_overrides=_parse_sections(args.compare_section)),
                         indent=2, allow_nan=False))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
