"""Simultaneous output backlash at a rigid TCP for one to three revolute joints."""
import argparse
from itertools import product
import json
import math

from core.assembly.frames import transform_point
from core.assembly.kinematics import forward_kinematics
from .arm import build_arm
from .gearbox_catalog import _backlash_error
from .payload import _sample_poses, default_waypoints, load_waypoints


def backlash_sweep(joint_spans, allowable_m, *, tcp_m=(0.,0.,0.), waypoints=None, interior_samples=0):
    arm = build_arm()
    names = [joint.name for joint in arm.actuated_joints()]
    if not 1 <= len(joint_spans) <= 3:
        raise ValueError("Specify one to three joint backlash spans")
    spans = {}
    for joint, span in joint_spans:
        span = float(span)
        if joint not in names or joint in spans or not 0 <= span <= math.tau:
            raise ValueError("Each backlash requires a distinct modeled joint and full span in [0, 2π] rad")
        spans[joint] = span
    if len(tcp_m) != 3 or any(type(v) not in (float,int) or not math.isfinite(v) for v in tcp_m):
        raise ValueError("TCP requires three finite tool-local coordinates in metres")
    if not math.isfinite(allowable_m) or allowable_m < 0:
        raise ValueError("Allowable TCP displacement must be finite and nonnegative")
    poses = _sample_poses(arm, default_waypoints() if waypoints is None else waypoints, interior_samples)
    indices = [names.index(joint) for joint in spans]
    largest = bound = None
    individual = {}
    corners = 0
    for name, q in poses.items():
        nominal = transform_point(forward_kinematics(arm,q).tool, tcp_m)
        per_joint = {}
        for joint, span in spans.items():
            d = _backlash_error(joint,{name:q},span,allowable_m,tcp_m)["centered_tool_error_m"]
            per_joint[joint] = d
            if joint not in individual or d > individual[joint]["error_m"]:
                individual[joint] = dict(error_m=d, pose=name, passes=d <= allowable_m)
        total = math.fsum(per_joint.values())
        if bound is None or total > bound["error_m"]:
            bound = dict(error_m=total, pose=name, joints_rad=q, individual_chords_m=per_joint)

        flanks = [(-span/2,span/2) if span else (0.,) for span in spans.values()]
        for offsets in product(*flanks):
            shifted = q.copy()
            for index, offset in zip(indices, offsets):
                shifted[index] += offset
            point = transform_point(forward_kinematics(arm,shifted).tool, tcp_m)
            error = math.dist(point,nominal)
            if not math.isfinite(error):
                raise ValueError("Unrepresentable TCP corner displacement")
            if largest is None or error > largest["error_m"]:
                largest = dict(error_m=error, pose=name, joints_rad=q, perturbed_joints_rad=shifted,
                               offsets_rad=dict(zip(spans,offsets)), nominal_tcp_m=nominal.tolist(), tcp_m=point.tolist())
            corners += 1
    if largest["error_m"] > allowable_m:
        verdict = "observed_exceedance"
    elif bound["error_m"] <= allowable_m:
        verdict = "bounded_within_limit"
    else:
        verdict = "inconclusive"
    return dict(full_spans_rad=spans, tcp_tool_local_m=list(tcp_m), allowable_m=allowable_m,
                pose_count=len(poses), evaluated_corners=corners, individual_joints=individual,
                observed_corner_max=largest, continuous_play_upper_bound=bound, verdict=verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint-backlash", required=True, action="append", nargs=2, metavar=("JOINT","FULL_SPAN_RAD"))
    parser.add_argument("--allowable-m", required=True, type=float)
    parser.add_argument("--tcp-m", type=float, nargs=3, default=(0.,0.,0.), metavar=("X","Y","Z"))
    parser.add_argument("--waypoints", help="JSON object mapping pose names to six joint angles in radians")
    parser.add_argument("--interior-samples", type=int, default=0)
    args = parser.parse_args()
    try:
        poses = load_waypoints(args.waypoints) if args.waypoints else None
        print(json.dumps(backlash_sweep(args.joint_backlash,args.allowable_m,tcp_m=args.tcp_m,
                         waypoints=poses,interior_samples=args.interior_samples),indent=2,allow_nan=False))
    except (ValueError,OSError,OverflowError) as exc:
        parser.error(str(exc))
