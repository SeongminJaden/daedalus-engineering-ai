"""Simultaneous output backlash at a rigid TCP for one to three revolute joints."""
import argparse
import heapq
from itertools import count, product
import json
import math
import struct

import numpy as np

from core.assembly.frames import transform_point
from core.assembly.kinematics import forward_kinematics
from .arm import build_arm
from .gearbox_catalog import _backlash_error, pointing_excursion
from .payload import _sample_poses, default_waypoints, load_waypoints


def _observation(arm, name, q, nominal, tcp, indices, spans, offsets, nominal_rotation=None, pointing=None):
    shifted = q.copy()
    for index, offset in zip(indices, offsets):
        shifted[index] += offset
    tool = forward_kinematics(arm,shifted).tool
    point = transform_point(tool,tcp)
    error = math.dist(point,nominal)
    if not math.isfinite(error):
        raise ValueError("Unrepresentable TCP displacement")
    result = dict(error_m=error, pose=name, joints_rad=q, perturbed_joints_rad=shifted,
                offsets_rad=dict(zip(spans,offsets)), nominal_tcp_m=nominal.tolist(), tcp_m=point.tolist())
    if nominal_rotation is not None:
        relative = nominal_rotation.T @ tool[:3,:3]
        sine = math.hypot(relative[2,1]-relative[1,2], relative[0,2]-relative[2,0], relative[1,0]-relative[0,1])
        angle = math.atan2(sine, relative.trace()-1.)
        result["error_rad"] = min(angle, math.fsum(abs(v) for v in offsets))
    if pointing is not None:
        local_direction, nominal_direction = pointing
        moved = tool[:3,:3] @ local_direction
        result["pointing_error_rad"] = math.atan2(math.hypot(*np.cross(nominal_direction, moved)), nominal_direction @ moved)
        result["nominal_direction_world"] = nominal_direction.tolist()
        result["perturbed_direction_world"] = moved.tolist()
    return result


def _pointing_spec(values):
    if len(values) != 4 or any(type(v) not in (float,int) or not math.isfinite(v) for v in values):
        raise ValueError("Pointing check needs a finite tool-local direction and angular limit")
    scale = max(abs(v) for v in values[:3])
    cap = values[3]
    if not scale or not 0 <= cap <= math.pi:
        raise ValueError("Pointing direction must be nonzero and its limit in [0, π]")
    direction = [v/scale for v in values[:3]]
    length = math.hypot(*direction)
    return [v/length for v in direction], cap


def _verdict(observed, upper, allowable):
    if observed > allowable:
        return "observed_exceedance"
    if upper <= allowable:
        return "bounded_within_limit"
    return "inconclusive"


def _refine(arm, spans, indices, tcp, poses, roots, observed, allowable, budget):
    # Every heap entry covers one complete cell. Replace the parent with both
    # children before inspecting a stop condition, preserving global coverage.
    serial = count()
    heap = [(-bound,next(serial),name,(0.,)*len(spans),tuple(spans.values()))
            for name, (_,bound) in roots.items()]
    heapq.heapify(heap)
    splits = 0
    while splits < budget and -heap[0][0] > allowable and observed["error_m"] <= allowable:
        neg_parent, _, name, center, widths = heapq.heappop(heap)
        axis = max(range(len(widths)), key=widths.__getitem__)
        small = list(widths)
        small[axis] /= 2
        for sign in (-1,1):
            child = list(center)
            child[axis] += sign*small[axis]/2
            sample = _observation(arm,name,poses[name],roots[name][0],tcp,indices,spans,child)
            if sample["error_m"] > observed["error_m"]:
                observed = sample
            chords = [_backlash_error(joint,{name:sample["perturbed_joints_rad"]},width,allowable,tcp)
                      ["centered_tool_error_m"] for joint,width in zip(spans,small)]
            upper = min(-neg_parent, math.fsum([sample["error_m"],*chords]))
            heapq.heappush(heap,(-upper,next(serial),name,tuple(child),tuple(small)))
        splits += 1
    neg_bound, _, name, center, widths = heap[0]
    return dict(split_budget=budget, splits=splits, evaluated_child_centers=2*splits,
                observed_max=observed, continuous_upper_bound_m=-neg_bound, governing_pose=name,
                cell_center_offsets_rad=dict(zip(spans,center)), cell_full_spans_rad=dict(zip(spans,widths)))


def _greatest_accepted(ceiling, accepts):
    # Nonnegative finite binary64 values have the same ordering as their
    # unsigned bit patterns. Bisection needs at most 63 bound evaluations.
    def bits(x):
        return struct.unpack(">Q",struct.pack(">d",x))[0]

    def number(n):
        return struct.unpack(">d",struct.pack(">Q",n))[0]

    low, high = 0, bits(ceiling)
    while low < high:
        mid = (low+high+1)//2
        if accepts(number(mid)):
            low = mid
        else:
            high = mid-1
    return number(low)


def _worst_bound(widths, sensitivities, pointing):
    if pointing:
        errors = {name:min(math.pi, math.fsum(pointing_excursion(w, sine) for sine,w in zip(row,widths)))
                  for name,row in sensitivities.items()}
    else:
        errors = {name:math.fsum(2*(r*math.sin(w/4)) for r,w in zip(row,widths))
                  for name,row in sensitivities.items()}
    pose = max(errors,key=errors.get)
    return errors[pose], pose


def _size_scale(spans, sensitivities, allowable, ceiling, *, pointing=False):
    def evaluate(scale):
        widths = [span*scale for span in spans.values()]
        if max(widths) > math.tau:
            return math.inf, None
        return _worst_bound(widths, sensitivities, pointing)

    if allowable == 0 and any(r > 0 and w > 0 for row in sensitivities.values() for r,w in zip(row,spans.values())):
        scale = 0.
    else:
        scale = _greatest_accepted(ceiling, lambda value: evaluate(value)[0] <= allowable)
    error, pose = evaluate(scale)
    if scale == ceiling:
        constraint = "requested_scale_ceiling"
    elif any(span*math.nextafter(scale,math.inf) > math.tau for span in spans.values()):
        constraint = "one_turn_domain"
    else:
        constraint = "pointing_angle_bound" if pointing else "tcp_chord_bound"
    record = dict(common_scale=scale, requested_scale_ceiling=ceiling, limiting_constraint=constraint,
                  scaled_full_spans_rad={name:w*scale for name,w in spans.items()}, governing_pose=pose)
    record["upper_bound_rad" if pointing else "upper_bound_m"] = error
    return record


def _single_joint_size(spans, joint, radii, position_limit, sines, pointing):
    names = list(spans)
    index = names.index(joint)
    limits = {"position_m": position_limit}
    if pointing is not None:
        limits["pointing_rad"] = pointing[1]

    def bounds(width):
        widths = list(spans.values())
        widths[index] = width
        values = {"position_m": _worst_bound(widths, radii, False)}
        if pointing is not None:
            values["pointing_rad"] = _worst_bound(widths, sines, True)
        return {key: dict(bound=value, limit=limits[key], pose=pose) for key,(value,pose) in values.items()}

    fixed = bounds(0.)
    record = dict(adjustable_joint=joint, fixed_full_spans_rad={j:w for j,w in spans.items() if j != joint},
                  fixed_play_bounds=fixed, maximum_full_span_rad=None)
    if any(row["bound"] > row["limit"] for row in fixed.values()):
        return dict(record, status="fixed_play_bound_exceeds_limit")
    zero_sensitive = (position_limit == 0 and any(row[index] > 0 for row in radii.values())
                      or pointing is not None and pointing[1] == 0 and any(row[index] > 0 for row in sines.values()))
    def accepts(width):
        return all(row["bound"] <= row["limit"] for row in bounds(width).values())
    width = 0. if zero_sensitive else _greatest_accepted(math.tau, accepts)
    record.update(status="bounded_within_limit", maximum_full_span_rad=width, sized_bounds=bounds(width))
    return record


def backlash_sweep(joint_spans, allowable_m, *, tcp_m=(0.,0.,0.), waypoints=None, interior_samples=0,
                   max_splits=0, size_scale_up_to=None, orientation_limit_rad=None, pointing=None,
                   size_joint=None, replacement_spans_rad=None):
    options = dict(tcp_m=tcp_m, waypoints=waypoints, interior_samples=interior_samples, max_splits=max_splits,
                   orientation_limit_rad=orientation_limit_rad, pointing=pointing)
    if replacement_spans_rad is not None:
        if (size_joint is None or not 1 <= len(replacement_spans_rad) <= 32 or any(
                type(w) not in (float,int) or not 0 <= w <= math.tau for w in replacement_spans_rad)):
            raise ValueError("Replacement catalog requires an adjustable joint and 1 to 32 full spans in [0, 2π]")
    report = _sweep(joint_spans, allowable_m, **options, size_joint=size_joint, size_scale_up_to=size_scale_up_to)
    if replacement_spans_rad is None:
        return report
    candidates = []
    for width in sorted(set(replacement_spans_rad)):
        spans = dict(report["full_spans_rad"])
        spans[size_joint] = width
        item = _sweep(list(spans.items()), allowable_m, **options)
        refined = item.get("subdivision")
        position = dict(verdict=item["verdict"], allowable_m=allowable_m,
                        observed_max=refined["observed_max"] if refined else item["observed_corner_max"],
                        upper_bound_m=refined["continuous_upper_bound_m"] if refined else item["continuous_play_upper_bound"]["error_m"])
        checks = {"position": position}
        for key in ("frame_orientation","axis_pointing"):
            if key in item:
                checks[key] = item[key]
        verdicts = {check["verdict"] for check in checks.values()}
        verdict = ("observed_exceedance" if "observed_exceedance" in verdicts else
                   "inconclusive" if "inconclusive" in verdicts else "bounded_within_limit")
        candidates.append(dict(full_span_rad=width, verdict=verdict, checks=checks))
    report["single_joint_sizing"]["catalog"] = candidates
    return report


def _sweep(joint_spans, allowable_m, *, tcp_m=(0.,0.,0.), waypoints=None, interior_samples=0, max_splits=0, size_scale_up_to=None, orientation_limit_rad=None, pointing=None, size_joint=None):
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
    if orientation_limit_rad is not None and (type(orientation_limit_rad) not in (int,float)
            or not 0 <= orientation_limit_rad <= math.pi):
        raise ValueError("Frame orientation limit must be finite and in [0, π] radians")
    if not math.isfinite(allowable_m) or allowable_m < 0:
        raise ValueError("Allowable TCP displacement must be finite and nonnegative")
    if type(max_splits) is not int or not 0 <= max_splits <= 1024:
        raise ValueError("Subdivision budget must be an integer from 0 to 1024")
    if size_scale_up_to is not None and (type(size_scale_up_to) not in (int,float)
            or not math.isfinite(size_scale_up_to) or size_scale_up_to <= 0):
        raise ValueError("Sizing requires a finite positive common scale ceiling")
    if size_joint is not None and size_joint not in spans:
        raise ValueError("Adjustable joint requires an explicit joint backlash entry")
    poses = _sample_poses(arm, default_waypoints() if waypoints is None else waypoints, interior_samples)
    indices = [names.index(joint) for joint in spans]
    pointing = _pointing_spec(pointing) if pointing is not None else None
    point_witness = point_bound = None
    largest = bound = angular_witness = None
    individual = {}
    roots = {}
    sizing_radii = {}
    sizing_sines = {}
    corners = 0
    for name, q in poses.items():
        tool = forward_kinematics(arm,q).tool
        nominal = transform_point(tool, tcp_m)
        rotation = tool[:3,:3] if orientation_limit_rad is not None else None
        directions = (pointing[0], tool[:3,:3] @ pointing[0]) if pointing is not None else None
        angular_steps = []
        per_joint = {}
        pose_radii = []
        for joint, span in spans.items():
            geometry = _backlash_error(joint,{name:q},span,allowable_m,tcp_m,pointing)
            if pointing is not None:
                angular_steps.append(geometry["pointing"]["centered_axis_error_rad"])
                if size_scale_up_to is not None or size_joint is not None:
                    sizing_sines.setdefault(name, []).append(geometry["pointing"]["axis_sine"])
            d = geometry["centered_tool_error_m"]
            pose_radii.append(geometry["radius_m"])
            per_joint[joint] = d
            if joint not in individual or d > individual[joint]["error_m"]:
                individual[joint] = dict(error_m=d, pose=name, passes=d <= allowable_m)
        if size_scale_up_to is not None or size_joint is not None:
            sizing_radii[name] = pose_radii
        total = math.fsum(per_joint.values())
        if max_splits:
            roots[name] = (nominal,total)
        if bound is None or total > bound["error_m"]:
            bound = dict(error_m=total, pose=name, joints_rad=q, individual_chords_m=per_joint)

        if pointing is not None:
            # Insert joint perturbations from base to tip. At each step the
            # downstream joints remain nominal; upstream rigid motion preserves angles.
            pose_upper = min(math.pi, math.fsum(angular_steps))
            if point_bound is None or pose_upper > point_bound["error_rad"]:
                point_bound = dict(error_rad=pose_upper, pose=name, individual_angles_rad=dict(zip(spans,angular_steps)))

        flanks = [(-span/2,span/2) if span else (0.,) for span in spans.values()]
        for offsets in product(*flanks):
            sample = _observation(arm,name,q,nominal,tcp_m,indices,spans,offsets,rotation,directions)
            if pointing is not None:
                sample["pointing_error_rad"] = min(sample["pointing_error_rad"], pose_upper)
                if point_witness is None or sample["pointing_error_rad"] > point_witness["pointing_error_rad"]:
                    point_witness = sample
            if rotation is not None and (angular_witness is None or sample["error_rad"] > angular_witness["error_rad"]):
                angular_witness = sample
            if largest is None or sample["error_m"] > largest["error_m"]:
                largest = sample
            corners += 1
    refinement = None
    observed, upper = largest["error_m"], bound["error_m"]
    if max_splits:
        refinement = _refine(arm,spans,indices,tcp_m,poses,roots,largest,allowable_m,max_splits)
        observed, upper = refinement["observed_max"]["error_m"], refinement["continuous_upper_bound_m"]
    verdict = _verdict(observed, upper, allowable_m)
    result = dict(full_spans_rad=spans, tcp_tool_local_m=list(tcp_m), allowable_m=allowable_m,
                pose_count=len(poses), evaluated_corners=corners, individual_joints=individual,
                observed_corner_max=largest, continuous_play_upper_bound=bound, verdict=verdict)
    if angular_witness is not None:
        upper_rad = min(math.pi, math.fsum(width/2 for width in spans.values()))
        result["frame_orientation"] = dict(allowable_rad=orientation_limit_rad, observed_corner_max=angular_witness,
                continuous_upper_bound_rad=upper_rad,
                verdict=_verdict(angular_witness["error_rad"], upper_rad, orientation_limit_rad))
    if pointing is not None:
        result["axis_pointing"] = dict(tool_local_direction=pointing[0], allowable_rad=pointing[1],
                observed_corner_max=point_witness, continuous_play_upper_bound=point_bound,
                verdict=_verdict(point_witness["pointing_error_rad"], point_bound["error_rad"], pointing[1]))
    if refinement is not None:
        result["subdivision"] = refinement
    if size_joint is not None:
        result["single_joint_sizing"] = _single_joint_size(spans, size_joint, sizing_radii, allowable_m, sizing_sines, pointing)
    if size_scale_up_to is not None:
        position_size = _size_scale(spans,sizing_radii,allowable_m,size_scale_up_to)
        result["common_scale_sizing"] = position_size
        if pointing is not None:
            axis_size = _size_scale(spans,sizing_sines,pointing[1],size_scale_up_to,pointing=True)
            result["axis_pointing"]["common_scale_sizing"] = axis_size
            result["position_and_pointing_scale"] = min(position_size["common_scale"], axis_size["common_scale"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint-backlash", required=True, action="append", nargs=2, metavar=("JOINT","FULL_SPAN_RAD"))
    parser.add_argument("--pointing", type=float, nargs=4, metavar=("X","Y","Z","LIMIT_RAD"),
                        help="Tool-local direction and its pointing error allowance")
    parser.add_argument("--orientation-limit-rad", type=float, help="Optional full-frame angular error allowance in radians")
    parser.add_argument("--allowable-m", required=True, type=float)
    parser.add_argument("--tcp-m", type=float, nargs=3, default=(0.,0.,0.), metavar=("X","Y","Z"))
    parser.add_argument("--waypoints", help="JSON object mapping pose names to six joint angles in radians")
    parser.add_argument("--interior-samples", type=int, default=0)
    parser.add_argument("--max-splits", type=int, default=0, help="Global subdivision budget across all poses (0 to 1024)")
    parser.add_argument("--replacement-spans-rad", type=float, nargs="+",
                        help="Candidate output full spans for the adjustable joint (up to 32 entries)")
    parser.add_argument("--size-joint", help="Find allowable full play for one joint with every other supplied span fixed")
    parser.add_argument("--size-scale-up-to", type=float, help="Size the TCP position and optional pointing bounds up to this common scale")
    args = parser.parse_args()
    try:
        poses = load_waypoints(args.waypoints) if args.waypoints else None
        print(json.dumps(backlash_sweep(args.joint_backlash,args.allowable_m,tcp_m=args.tcp_m,
                         waypoints=poses,interior_samples=args.interior_samples,max_splits=args.max_splits,
                         size_scale_up_to=args.size_scale_up_to,orientation_limit_rad=args.orientation_limit_rad,pointing=args.pointing,
                         size_joint=args.size_joint,replacement_spans_rad=args.replacement_spans_rad),indent=2,allow_nan=False))
    except (ValueError,OSError,OverflowError) as exc:
        parser.error(str(exc))
