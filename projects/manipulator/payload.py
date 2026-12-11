"""Screen the six-axis arm across two poses using illustrative output limits."""
import argparse
from dataclasses import asdict
import json

from core.assembly import static_payload_envelope
from core.materials import get_material
from .arm import build_arm, stretched_pose
from .spec import SPEC


def screen(limits_nm, target_kg=SPEC.payload_kg, margin=SPEC.torque_margin, *,
           tool_mass_kg=0.0, tool_com_m=(0.0, 0.0, 0.0)):
    arm = build_arm()
    names = [joint.name for joint in arm.actuated_joints()]
    limits = dict(zip(names, limits_nm, strict=True))
    poses = {"extended": stretched_pose().tolist(), "bent": [0, .5, -1, 0, .5, 0]}
    density = get_material(arm.material_id).density_kg_m3
    result = static_payload_envelope(arm, poses, limits, density, margin=margin,
                                     target_kg=target_kg,
                                     tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m)
    return dict(model=arm.name, analysis="static gravity at two poses",
                tool_mass_kg=tool_mass_kg, tool_com_m=list(tool_com_m),
                margin=margin, limits_nm=limits, poses_rad=poses,
                **asdict(result), target_within_static_limits=result.accepts(target_kg))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True,
                        help="Joint output limits in order from J1 to J6")
    parser.add_argument("--target-kg", type=float, default=SPEC.payload_kg,
                        help="Additional payload at the tool origin in kg")
    parser.add_argument("--tool-mass-kg", type=float, default=0.0,
                        help="Fixed tool mass in kg")
    parser.add_argument("--tool-com-m", nargs=3, type=float, default=(0., 0., 0.),
                        metavar=("X", "Y", "Z"), help="Tool-local centre of mass in metres")
    parser.add_argument("--margin", type=float, default=SPEC.torque_margin)
    args = parser.parse_args()
    try:
        result = screen(args.limits_nm, args.target_kg, args.margin,
                        tool_mass_kg=args.tool_mass_kg, tool_com_m=args.tool_com_m)
        print(json.dumps(result, indent=2, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
