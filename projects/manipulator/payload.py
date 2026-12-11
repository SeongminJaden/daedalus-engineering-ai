"""Screen a six-axis arm at named joint poses and optional intermediate samples."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path

from core.assembly import static_payload_envelope
from core.materials import get_material
from .arm import build_arm, stretched_pose
from .spec import SPEC


MAX_POSES = 256
MAX_WAYPOINT_BYTES = 64 * 1024


def _unique_names(pairs):
    waypoints = {}
    for name, angles in pairs:
        if name in waypoints:
            raise ValueError(f"Duplicate waypoint name {name!r}")
        waypoints[name] = angles
    return waypoints


def load_waypoints(path):
    """Read an ordered JSON object without silently discarding duplicate poses."""
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_WAYPOINT_BYTES + 1)
    if len(data) > MAX_WAYPOINT_BYTES:
        raise ValueError("Waypoint file exceeds 64 KiB")
    waypoints = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_names)
    if not isinstance(waypoints, dict):
        raise ValueError("Expected a JSON object mapping waypoint names to joint angles")
    return waypoints


def _sample_poses(arm, waypoints, interior_samples):
    if not isinstance(waypoints, dict) or not waypoints:
        raise ValueError("Provide at least one named waypoint")
    if type(interior_samples) is not int or not 0 <= interior_samples <= MAX_POSES - 2:
        raise ValueError(f"Expected 0 to {MAX_POSES - 2} interior samples per segment")
    if len(waypoints) + (len(waypoints) - 1) * interior_samples > MAX_POSES:
        raise ValueError(f"At most {MAX_POSES} total poses including waypoints are allowed")

    poses = {}
    previous = None
    for segment, (name, angles) in enumerate(waypoints.items()):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Expected a nonempty waypoint name")
        if (not isinstance(angles, (list, tuple)) or len(angles) != arm.dof
                or any(type(q) not in (float, int) or not math.isfinite(q) for q in angles)
                or not arm.within_limits(angles)):
            raise ValueError(f"Expected {arm.dof} finite in-range angles for {name!r}")
        if previous is not None:
            for step in range(1, interior_samples + 1):
                label = f"segment-{segment}@{step}/{interior_samples + 1}"
                if label in waypoints:
                    raise ValueError(f"Waypoint name conflicts with sample {label!r}")
                fraction = step / (interior_samples + 1)
                poses[label] = [a + fraction * (b - a) for a, b in zip(previous, angles)]
        poses[name] = list(angles)
        previous = angles
    return poses


def screen(limits_nm, target_kg=SPEC.payload_kg, margin=SPEC.torque_margin, *,
           tool_mass_kg=0.0, tool_com_m=(0.0, 0.0, 0.0),
           waypoints=None, interior_samples=0):
    arm = build_arm()
    names = [joint.name for joint in arm.actuated_joints()]
    limits = dict(zip(names, limits_nm, strict=True))
    if waypoints is None:
        waypoints = {"extended": stretched_pose().tolist(), "bent": [0, .5, -1, 0, .5, 0]}
    poses = _sample_poses(arm, waypoints, interior_samples)
    density = get_material(arm.material_id).density_kg_m3
    result = static_payload_envelope(arm, poses, limits, density, margin=margin,
                                     target_kg=target_kg,
                                     tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m)
    analysis = "static gravity at two poses" if len(poses) == 2 else "static gravity at sampled poses"
    return dict(model=arm.name, analysis=analysis, interior_samples=interior_samples,
                sample_count=len(poses),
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
    parser.add_argument("--waypoints", type=Path, help="JSON object of named J1–J6 angles in radians")
    parser.add_argument("--interior-samples", type=int, default=0,
                        help="Equally spaced interior poses per joint-space segment")
    args = parser.parse_args()
    try:
        waypoints = load_waypoints(args.waypoints) if args.waypoints else None
        result = screen(args.limits_nm, args.target_kg, args.margin,
                        waypoints=waypoints, interior_samples=args.interior_samples,
                        tool_mass_kg=args.tool_mass_kg, tool_com_m=args.tool_com_m)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        parser.error(str(exc))
