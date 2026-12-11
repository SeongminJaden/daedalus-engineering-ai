"""Screen the six-axis arm across two poses using illustrative output limits."""
import argparse
from dataclasses import asdict
import json

from core.assembly import static_payload_envelope
from core.materials import get_material
from .arm import build_arm, stretched_pose
from .spec import SPEC


def screen(limits_nm, target_kg=SPEC.payload_kg, margin=SPEC.torque_margin):
    arm = build_arm()
    names = [joint.name for joint in arm.actuated_joints()]
    limits = dict(zip(names, limits_nm, strict=True))
    poses = {"extended": stretched_pose().tolist(), "bent": [0, .5, -1, 0, .5, 0]}
    density = get_material(arm.material_id).density_kg_m3
    result = static_payload_envelope(arm, poses, limits, density, margin=margin)
    return dict(model=arm.name, analysis="static gravity at two poses",
                target_kg=target_kg, margin=margin, limits_nm=limits, poses_rad=poses,
                **asdict(result), target_within_static_limits=result.accepts(target_kg))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True,
                        help="Joint output limits in order from J1 to J6")
    parser.add_argument("--target-kg", type=float, default=SPEC.payload_kg)
    parser.add_argument("--margin", type=float, default=SPEC.torque_margin)
    args = parser.parse_args()
    try:
        print(json.dumps(screen(args.limits_nm, args.target_kg, args.margin),
                         indent=2, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
