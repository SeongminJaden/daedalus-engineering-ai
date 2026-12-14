"""Single-axis, zero-speed acceleration of the rigid six-axis arm."""
import argparse
from fractions import Fraction
from itertools import product
import json
import math

import numpy as np

from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector, joint_torques, position_jacobian, transform_point
from core.assembly.kinematics import supporting_joints, inverse_kinematics
from core.assembly.payload import _rated_interval
from core.materials import get_material
from physics.dynamics.actuator import DriveDemand, motor_speed_rad_s, motor_torque_nm, reflected_inertia_kg_m2
from physics.dynamics.equations import coriolis_matrix, mass_matrix
from .arm import Section, build_arm, starting_sections
from .payload import MAX_POSES, _assess_wall_endpoints, _wall_deviations, _parse_sections, _sample_poses, _section_changes, load_waypoints
from .payload_bending import _line_sphere_interval, _tcp_bending_check, beam_response, forearm_stress_check
from .wall_sizing import minimum_holding_rating
from .startup_stress import forearm_startup_stress, startup_tcp_bending


def _acceleration_interval(names, gravity, inertia_column, ratings):
    result = _rated_interval(names, gravity, inertia_column, ratings, "rad_s2")
    result["static_holding_passes"] = all(abs(g) <= cap for g,cap in zip(gravity,ratings))
    return result


def _speed_bound(square, *, lower):
    """Round an exact squared bound inward on the binary64 speed grid."""
    if square is None or square == 0:
        return None if square is None else 0.
    square = Fraction(square)
    exponent = square.numerator.bit_length() - square.denominator.bit_length()
    if square < Fraction(2)**exponent:
        exponent -= 1
    # A normal speed has 53 significant bits. Subnormals share one spacing.
    spacing = Fraction(2)**max(-1074, exponent//2 - 52)
    scaled = square / spacing**2
    steps = math.isqrt(scaled.numerator // scaled.denominator)
    if lower and steps**2 < scaled:
        steps += 1
    return float(steps * spacing)


def _running_speed_interval(names, gravity, unit_velocity_load, ratings, reserve):
    caps = [Fraction(rating) * (1 - Fraction(reserve)) for rating in ratings]
    return _speed_magnitude_interval(names, gravity, unit_velocity_load, caps)


def _speed_magnitude_interval(names, biases, slopes, caps):
    interval = _rated_interval(names, biases, slopes, caps, "speed_squared", nonnegative=True, exact=True)
    for edge in ("minimum", "maximum"):
        square = interval.pop(edge + "_speed_squared")
        interval[edge + "_speed_magnitude_rad_s"] = _speed_bound(square, lower=edge == "minimum")
    low, high = interval["minimum_speed_magnitude_rad_s"], interval["maximum_speed_magnitude_rad_s"]
    if low is not None and high is not None and low > high:
        interval.update(feasible=False, reason="no representable speed inside interval",
                        minimum_speed_magnitude_rad_s=None, maximum_speed_magnitude_rad_s=None)
    return interval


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


def _motion_corners(speeds, accelerations):
    low, high = speeds
    nearest = 0. if low <= 0 <= high else min(abs(low), abs(high))
    farthest = max(abs(low), abs(high))
    corners = []
    for magnitude in sorted({nearest, farthest}):
        witnesses = [0.] if magnitude == 0 else sorted({v for v in (-magnitude, magnitude) if low <= v <= high})
        for alpha in sorted(set(accelerations)):
            corners.append((Fraction(magnitude)**2, Fraction(alpha), witnesses))
    return corners


def _rectangle_payload_interval(names, arm_terms, payload_terms, speeds, accelerations, ratings, reserve):
    # Each corner supplies an affine signed joint torque in payload mass.
    witnesses, biases, slopes, caps = [], [], [], []
    for square, alpha, speeds_at_corner in _motion_corners(speeds, accelerations):
        for i, name in enumerate(names):
            witnesses.append(dict(joint=name, speed_rad_s=[float(v) for v in speeds_at_corner],
                                  acceleration_rad_s2=float(alpha)))
            for terms, sink in ((arm_terms, biases), (payload_terms, slopes)):
                g, velocity, inertia = (Fraction(term[i]) for term in terms)
                sink.append(g + velocity*square + inertia*alpha)
            caps.append(Fraction(ratings[i])*(1-Fraction(reserve)))
    result = _rated_interval(range(len(witnesses)), biases, slopes, caps, "kg", nonnegative=True)
    for source, target in (("lower_limiting_joints", "lower_witnesses"), ("upper_limiting_joints", "upper_witnesses"),
                           ("constant_overloads", "constant_overloads")):
        result[target] = [witnesses[i] for i in result.pop(source)]
    return result


def _output_motion_rectangle(names, gravity, unit_velocity_load, column, speeds, accelerations, ratings, reserve):
    corners = _motion_corners(speeds, accelerations)
    rows = {}
    for i, name in enumerate(names):
        loads = [Fraction(gravity[i]) + Fraction(unit_velocity_load[i])*square + Fraction(column[i])*alpha
                 for square, alpha, _ in corners]
        peak = max(abs(load) for load in loads)
        minimum = minimum_holding_rating(peak, reserve)
        witnesses = [dict(speed_rad_s=float(speed), acceleration_rad_s2=float(alpha), output_nm=float(load))
                     for load, (_, alpha, speeds_at_corner) in zip(loads, corners, strict=True) if abs(load) == peak
                     for speed in speeds_at_corner]
        row = dict(minimum_output_nm=float(min(loads)), maximum_output_nm=float(max(loads)),
                   minimum_output_rating_nm=minimum, governing_corners=witnesses)
        if ratings is not None:
            row.update(output_rating_headroom_nm=float(ratings[i])-minimum, passes=bool(ratings[i] >= minimum))
        rows[name] = row
    return dict(speed_range_rad_s=list(speeds), acceleration_range_rad_s2=list(accelerations),
                reserve_fraction=reserve, joints=rows,
                all_output_ratings_pass=None if ratings is None else all(row["passes"] for row in rows.values()))


def _attach_witnesses(interval, witnesses):
    for source, destination in (("lower_limiting_joints","lower_witnesses"),
                                ("upper_limiting_joints","upper_witnesses"),
                                ("constant_overloads","constant_overloads")):
        interval[destination] = [witnesses[i] for i in interval.pop(source)]


def _common_speed(rows, accelerations, requested_speeds, reserve):
    witnesses, biases, slopes, caps = [], [], [], []
    for alpha in sorted(set(accelerations)):
        for pose, joint, gravity, velocity, inertia, cap in rows:
            witnesses.append(dict(pose=pose, joint=joint, acceleration_rad_s2=float(alpha)))
            biases.append(gravity + inertia*Fraction(alpha))
            slopes.append(velocity)
            caps.append(cap)
    interval = _speed_magnitude_interval(range(len(witnesses)), biases, slopes, caps)
    _attach_witnesses(interval,witnesses)
    extrema = _motion_corners(requested_speeds, (0.,))
    low, high = interval["minimum_speed_magnitude_rad_s"], interval["maximum_speed_magnitude_rad_s"]
    interval.update(acceleration_range_rad_s2=list(accelerations), reserve_fraction=reserve,
                    requested_range_passes=bool(interval["feasible"] and extrema[0][0] >= Fraction(low)**2
                                                and (high is None or extrema[-1][0] <= Fraction(high)**2)))
    return interval


def _common_acceleration(rows, speeds, requested, reserve, *, include_speed):
    witnesses, biases, slopes, caps = [], [], [], []
    for square, _, signed_speeds in _motion_corners(speeds, (0.,)):
        for pose, joint, gravity, velocity, inertia, cap in rows:
            witness = dict(pose=pose, joint=joint)
            if include_speed:
                witness["speeds_rad_s"] = signed_speeds
            witnesses.append(witness)
            biases.append(gravity + velocity*square)
            slopes.append(inertia)
            caps.append(cap)
    interval = _rated_interval(range(len(witnesses)), biases, slopes, caps, "rad_s2")
    _attach_witnesses(interval,witnesses)
    lower, upper = interval["minimum_rad_s2"], interval["maximum_rad_s2"]
    interval.update(reserve_fraction=reserve,
                    requested_range_passes=bool(interval["feasible"] and (lower is None or lower <= requested[0])
                                                and (upper is None or upper >= requested[1])))
    return interval


def _common_pose_capacity(intervals, requested):
    failed = [pose for pose, row in intervals.items() if not row["feasible"]]
    valid = {pose:row for pose,row in intervals.items() if row["feasible"]}
    low = max((row["minimum_kg"] for row in valid.values()), default=0.)
    high = min((row["maximum_kg"] for row in valid.values() if row["maximum_kg"] is not None), default=None)
    feasible = not failed and (high is None or low <= high)
    common = dict(feasible=feasible, individually_infeasible_poses=failed,
                  minimum_kg=low if feasible else None, maximum_kg=high if feasible else None,
                  requested_mass_passes=feasible and low <= requested and (high is None or requested <= high),
                  pose_intervals=intervals)
    for side, bound in (("lower",low),("upper",high)):
        key = "minimum_kg" if side == "lower" else "maximum_kg"
        common[side+"_witnesses"] = [dict(pose=pose, **witness)
            for pose,row in valid.items() if not failed and bound is not None and row[key] == bound
            for witness in row[side+"_witnesses"]]
    return common


def _common_output_ratings(rectangles, names, current_ratings):
    rows = {}
    for joint, current in zip(names, current_ratings, strict=True):
        cases = {pose:rectangle["joints"][joint] for pose,rectangle in rectangles.items()}
        required = max(case["minimum_output_rating_nm"] for case in cases.values())
        rows[joint] = dict(minimum_output_rating_nm=required, current_output_rating_nm=float(current),
                           required_upgrade_nm=max(0., required-float(current)),
                           governing_corners=[dict(pose=pose, **witness) for pose,case in cases.items()
                               if case["minimum_output_rating_nm"] == required for witness in case["governing_corners"]])
    return dict(joints=rows, joints_requiring_upgrade=[joint for joint,row in rows.items() if row["required_upgrade_nm"] > 0])


def _single_limit_upgrade(requirements, current):
    """Smallest upward change among ratios already meeting the other constraint."""
    if not requirements:
        return dict(status="no_single_limit_solution", new_limit=None, increase=None, feasible_ratios=[])
    chosen = max(current, min(requirements.values()))
    return dict(status="current_limit_sufficient" if chosen == current else "upgrade_required",
                new_limit=chosen, increase=chosen-current,
                feasible_ratios=[ratio for ratio, needed in requirements.items() if needed <= chosen])


def _motor_point(output, alpha, speed, ratio, rotor, inertia, transfer):
    driving, backdriving, holding = transfer or (1.,1.,1.)
    direction = speed if speed else alpha
    factor = 1.
    transmitted = output
    if direction == 0:
        mode, factor = "holding", holding
    elif output == 0:
        mode = "zero_output"
    elif (output > 0) == (direction > 0):
        mode, factor = "motoring", driving
    else:
        mode, transmitted = "backdriving", output*backdriving
    total = motor_torque_nm(DriveDemand(transmitted, speed, alpha, inertia), ratio, rotor, efficiency=factor)
    if not math.isfinite(total):
        raise ValueError("Motor ratio evaluation produced nonfinite torque")
    reading = dict(acceleration_rad_s2=float(alpha), output_nm=float(output),
                   load_at_motor_nm=float(transmitted/(ratio*factor)), rotor_nm=float(rotor*ratio*alpha),
                   motor_nm=total)
    if transfer is not None:
        reading["transfer_mode"] = mode
    return reading


def _shaft_curve_check(curve, ratio, speed, point, reserve):
    signed_speed = Fraction(ratio)*Fraction(speed)
    magnitude = abs(signed_speed)
    required = Fraction(abs(point["motor_nm"]))/(1-Fraction(reserve))
    if magnitude > curve[-1][0]:
        return dict(status="outside_speed_range", passes=False, available_nm=None, spare_nm=None, required_nm=float(required)), None, required
    for (lo,a), (hi,b) in zip(curve,curve[1:]):
        if magnitude <= hi:
            available = Fraction(a)+(Fraction(b)-Fraction(a))*(magnitude-Fraction(lo))/(Fraction(hi)-Fraction(lo))
            spare = available-required
            return dict(status="within_curve" if spare >= 0 else "torque_exceeds_curve",
                        passes=spare >= 0, available_nm=float(available), spare_nm=float(spare), required_nm=float(required)), available, required


def _braking_allowance(worst, primary_failure):
    result = dict(status="no_braking", maximum_additional_reduction_fraction=None,
                  limiting_point=None, primary_curve_passes=primary_failure is None,
                  primary_failure=primary_failure)
    if worst is None:
        return result
    (_, fraction), witness = worst
    result["limiting_point"] = witness
    if witness["available_nm"] is None:
        result["status"] = "missing_speed_coverage"
    elif not witness["passes"]:
        result["status"] = "already_insufficient"
    else:
        # Round inward so the reported fractional reduction remains admissible.
        value = float(fraction)
        result.update(status="braking_covered", maximum_additional_reduction_fraction=
                      math.nextafter(value,0.) if value > fraction else value)
    return result


def _power_limited_speeds(speeds, cap, directional_loads):
    lower, upper = map(Fraction,speeds)
    boundaries = {}
    for direction, (coefficient,witness) in directional_loads.items():
        ceiling = Fraction(cap)/coefficient
        if direction < 0 and -ceiling >= lower:
            lower = -ceiling
            boundaries["lower_witness"] = witness
        if direction > 0 and ceiling <= upper:
            upper = ceiling
            boundaries["upper_witness"] = witness
    feasible = lower <= upper
    low, high = None, None
    if feasible:
        low, high = float(lower), float(upper)
        if low < lower:
            low = math.nextafter(low,math.inf)
        if high > upper:
            high = math.nextafter(high,-math.inf)
        feasible = low <= high
    return dict(feasible=feasible, minimum_rad_s=low if feasible else None, maximum_rad_s=high if feasible else None,
                requested_minimum_rad_s=float(speeds[0]), requested_maximum_rad_s=float(speeds[1]), **boundaries)


def _joint_travel_check(joint, axis, poses, travel):
    bounds = [None if v is None else Fraction(v) for v in (joint.lower_limit,joint.upper_limit)]
    starts = {name:Fraction(q[axis]) for name,q in poses.items()}
    rows = {}
    for name,start in starts.items():
        end = start+Fraction(travel)
        lo,hi = bounds
        start_ok = (lo is None or start >= lo) and (hi is None or start <= hi)
        end_ok = (lo is None or end >= lo) and (hi is None or end <= hi)
        rows[name] = dict(start_rad=float(start), end_rad=float(end), start_within_limits=start_ok,
                          end_within_limits=end_ok, passes=start_ok and end_ok,
                          available_negative_rad=None if lo is None else float(start-lo),
                          available_positive_rad=None if hi is None else float(hi-start))
    low = None if bounds[0] is None else bounds[0]-min(starts.values())
    high = None if bounds[1] is None else bounds[1]-max(starts.values())
    lo,hi = (None if edge is None else float(edge) for edge in (low,high))
    if lo is not None and lo < low:
        lo = math.nextafter(lo,math.inf)
    if hi is not None and hi > high:
        hi = math.nextafter(hi,-math.inf)
    valid_starts = all(row["start_within_limits"] for row in rows.values())
    failed = [name for name,row in rows.items() if not row["passes"]]
    return dict(joint=joint.name, requested_travel_rad=travel, lower_joint_limit_rad=joint.lower_limit,
                upper_joint_limit_rad=joint.upper_limit, passes=not failed, failed_poses=failed, poses=rows,
                valid_starting_poses=valid_starts, common_minimum_travel_rad=lo if valid_starts else None,
                common_maximum_travel_rad=hi if valid_starts else None,
                lower_limiting_poses=[name for name,v in starts.items() if low is not None and bounds[0]-v == low],
                upper_limiting_poses=[name for name,v in starts.items() if high is not None and bounds[1]-v == high])


def _arc_height_sites(point, pivot, normal, up, travel):
    radius = point-pivot
    transverse = radius-normal*np.dot(normal,radius)
    cosine, sine = float(up@transverse), float(up@np.cross(normal,transverse))
    sites = [0.,travel]
    if cosine or sine:
        phase = math.atan2(sine,cosine)+math.pi
        low,high = sorted(sites)
        minimum = phase+math.tau*math.ceil((low-phase)/math.tau)
        if low < minimum < high:
            sites.append(minimum)
    return sites


def _link_corners(arm,links):
    corners = {}
    for name in links:
        link = arm.link(name)
        section = link.genome.section
        half_y,half_z = section.outer_height_m/2,section.outer_width_m/2
        corners[name] = [(x,y,z) for x in (0.,link.length_m) for y in (-half_y,half_y) for z in (-half_z,half_z)]
    return corners


def _stroke_envelope_height(arm, axis, poses, travel_check, links, floor_m):
    corners = _link_corners(arm,links)
    moving_links = {name for name in links if travel_check["joint"] in supporting_joints(arm,name)}
    report = _sweep_boxes(arm,axis,poses,travel_check,corners,moving_links,floor_m,attached=False)
    return dict(links=list(links),**report)


def _attachment_geometry(boxes):
    corners, dimensions = {}, {}
    for box in boxes:
        if not isinstance(box,(tuple,list)) or len(box) != 7:
            raise ValueError("Each attachment needs a name, three center coordinates and three side lengths")
        name = box[0]
        if not isinstance(name,str) or not name.strip() or name in corners:
            raise ValueError("Attachment names must be nonempty and unique")
        geometry = np.asarray(box[1:],dtype=float)
        if geometry.shape != (6,) or not np.isfinite(geometry).all() or np.any(geometry[3:] <= 0):
            raise ValueError("Attachment boxes need finite center coordinates and positive finite side lengths")
        lo,hi = geometry[:3]-geometry[3:]/2, geometry[:3]+geometry[3:]/2
        if not np.isfinite(lo).all() or not np.isfinite(hi).all():
            raise ValueError("Attachment corner coordinates must be finite")
        corners[name] = [(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        dimensions[name] = dict(center_tool_m=geometry[:3].tolist(),size_tool_m=geometry[3:].tolist())
    return corners,dimensions


def _sweep_boxes(arm, axis, poses, travel_check, corners, moving_links, floor_m, *, attached):
    joint,travel = travel_check["joint"],travel_check["requested_travel_rad"]
    up = -gravity_vector(1.)
    results, worst = {}, None
    for name,q in poses.items():
        if not travel_check["poses"][name]["passes"]:
            results[name] = dict(status="joint_travel_exceeded")
            continue
        initial = forward_kinematics(arm,q)
        pivot,normal = initial.joint_origins[joint],initial.joint_axes[joint]
        poses_at = {0.:initial}
        best = None
        part_minima = {}
        for link,vertices in corners.items():
            part_best = None
            for vertex in vertices:
                point = transform_point(initial.tool if attached else initial.link_transforms[link],vertex)
                sites = _arc_height_sites(point,pivot,normal,up,travel) if link in moving_links else [0.]
                for delta in sites:
                    if delta not in poses_at:
                        angles = list(q)
                        angles[axis] += delta
                        poses_at[delta] = forward_kinematics(arm,angles)
                    pose_at = poses_at[delta]
                    world = transform_point(pose_at.tool if attached else pose_at.link_transforms[link],vertex)
                    height = float(up@world)
                    if part_best is None or height < part_best["minimum_height_m"]:
                        part_best = dict(status="evaluated",corner_local_m=list(vertex),corner_world_m=world.tolist(),
                                    minimum_height_m=height,travel_at_minimum_rad=delta,joint_angle_at_minimum_rad=q[axis]+delta)
            part_best["attachment" if attached else "link"] = link
            if best is None or part_best["minimum_height_m"] < best["minimum_height_m"]:
                best = part_best
            if attached:
                if floor_m is not None:
                    part_best.update(floor_headroom_m=part_best["minimum_height_m"]-floor_m,passes=part_best["minimum_height_m"]>=floor_m)
                part_minima[link] = part_best
        if attached:
            best = dict(best, by_attachment=part_minima)
        if floor_m is not None:
            best.update(floor_headroom_m=best["minimum_height_m"]-floor_m,passes=best["minimum_height_m"]>=floor_m)
        results[name] = best
        if worst is None or best["minimum_height_m"] < worst["minimum_height_m"]:
            worst = dict(pose=name,**best)
    report = dict(poses=results,lowest_valid_stroke=worst,all_strokes_evaluated=travel_check["passes"])
    if floor_m is not None:
        report.update(floor_height_m=floor_m,all_strokes_pass=travel_check["passes"] and all(r.get("passes",False) for r in results.values()))
    return report


def _stroke_tip_height(arm, axis, poses, travel_check, floor_m):
    joint, travel = travel_check["joint"],travel_check["requested_travel_rad"]
    rows, worst = {}, None
    up = -gravity_vector(1.)
    for name,q in poses.items():
        if not travel_check["poses"][name]["passes"]:
            rows[name] = dict(status="joint_travel_exceeded")
            continue
        initial = forward_kinematics(arm,q)
        pivot, normal = initial.joint_origins[joint],initial.joint_axes[joint]
        sites = _arc_height_sites(initial.tool_position(),pivot,normal,up,travel)
        values = []
        for delta in sites:
            angles = list(q)
            angles[axis] += delta
            tip = forward_kinematics(arm,angles).tool_position()
            values.append((float(up@tip),delta,float(angles[axis]),tip.tolist()))
        height,delta,angle,tip = min(values,key=lambda x:x[0])
        row = dict(status="evaluated",minimum_height_m=height,start_height_m=values[0][0],end_height_m=values[1][0],
                   travel_at_minimum_rad=delta, joint_angle_at_minimum_rad=angle, tip_world_m=tip)
        if floor_m is not None:
            row.update(floor_headroom_m=height-floor_m, passes=height >= floor_m)
        rows[name] = row
        if worst is None or height < worst["minimum_height_m"]:
            worst = dict(pose=name, **row)
    result = dict(world_up=up.tolist(), poses=rows, lowest_valid_stroke=worst,
                  all_strokes_evaluated=travel_check["passes"])
    if floor_m is not None:
        result.update(floor_height_m=floor_m, all_strokes_pass=travel_check["passes"] and
                      all(row.get("passes",False) for row in rows.values()))
    return result


def _floor_limited_prefix(arm, axis, poses, travel, links, attachments, floor, clearance):
    exact_threshold = Fraction(floor)+Fraction(clearance)
    threshold = float(exact_threshold)
    if threshold < exact_threshold:
        threshold = math.nextafter(threshold,math.inf)
    joint = arm.actuated_joints()[axis]
    def sweep(delta):
        angular = _joint_travel_check(joint,axis,poses,delta)
        if not angular["passes"]:
            name = angular["failed_poses"][0]
            return False, dict(criterion="joint_travel",pose=name,**angular["poses"][name])
        tip = _stroke_tip_height(arm,axis,poses,angular,threshold)
        minima = [dict(criterion="tool_tip",**tip["lowest_valid_stroke"])]
        if links:
            link = _stroke_envelope_height(arm,axis,poses,angular,links,threshold)
            minima.append(dict(criterion="link_envelope",**link["lowest_valid_stroke"]))
        if attachments:
            box = _sweep_boxes(arm,axis,poses,angular,attachments,set(attachments),threshold,attached=True)
            minima.append(dict(criterion="attachment",**box["lowest_valid_stroke"]))
        witness = min(minima,key=lambda row:row["minimum_height_m"])
        return witness["passes"],witness
    record = dict(requested_travel_rad=travel,floor_height_m=floor,clearance_m=clearance,
                  required_height_m=threshold,links=list(links or ()),attachments=list(attachments or ()))
    full_pass, end = sweep(travel)
    if end["criterion"] == "joint_travel":
        lift = dict(feasible=False, status="joint_travel_exceeded",minimum_lift_m=None,witness=end)
    else:
        required = max(Fraction(0),exact_threshold-Fraction(end["minimum_height_m"]))
        value = float(required)
        if value < required:
            value = math.nextafter(value,math.inf)
        lift = dict(feasible=True, status="lift_required" if required else "clearance_met",minimum_lift_m=value,witness=end)
    record["full_stroke_vertical_mount_lift"] = lift
    ok, start = sweep(0.)
    if not ok:
        return dict(record,status="invalid_start",feasible=False,maximum_signed_prefix_rad=None,limiting_witness=start)
    if full_pass:
        return dict(record,status="full_request",feasible=True,maximum_signed_prefix_rad=travel,minimum_witness=end)
    # Positive finite binary64 bit patterns are ordered by magnitude. Split their
    # indices so failed and passing bounds become adjacent in at most 63 sweeps.
    lo,hi = 0,int(np.float64(abs(travel)).view(np.uint64))
    best, failure = start,end
    def signed(bits):
        return math.copysign(np.uint64(bits).view(np.float64),travel)
    while hi-lo > 1:
        mid = (lo+hi)//2
        passes, evidence = sweep(signed(mid))
        if passes:
            lo,best = mid,evidence
        else:
            hi,failure = mid,evidence
    return dict(record,status="limited",feasible=True,maximum_signed_prefix_rad=signed(lo),
                first_rejected_prefix_rad=signed(hi),minimum_witness=best,limiting_witness=failure)


def _mount_lift_reach(arm, axis, poses, travel_check, lift, original_targets=None):
    displacement = -gravity_vector(1.)*lift
    tolerance = 1e-6
    rows, unresolved, outside, skipped = {}, [], [], []
    chain=arm.ordered_joints()
    base=forward_kinematics(arm,[0.]*arm.dof)
    yaw,shoulder=chain[:2]
    offset=base.joint_origins[shoulder.name]-base.joint_origins[yaw.name]
    yaw_axis=base.joint_axes[yaw.name]
    center=base.joint_origins[yaw.name]+yaw_axis*np.dot(yaw_axis,offset)
    # For this arm the shoulder lies on the yaw axis. Include the orbit radius
    # if the shoulder offset changes in a later version of the design.
    spans=[np.linalg.norm(base.joint_origins[shoulder.name]-center)]
    spans.extend(np.linalg.norm(j.origin_transform()[:3,3]) for j in chain[2:])
    spans.append(abs(arm.tip_link().length_m+arm.tool_offset_m))
    radius=math.fsum(spans)
    center=center+displacement
    for name,q in poses.items():
        stroke = travel_check["poses"][name]
        if not stroke["passes"]:
            rows[name] = dict(status="joint_travel_exceeded")
            skipped.append(name)
            continue
        seed = list(q)
        seed[axis] = stroke["end_rad"]
        target = (forward_kinematics(arm,seed).tool_position() if original_targets is None
                  else np.asarray(original_targets[name],dtype=float))
        # Express the unchanged world target in the translated base frame.
        ik = inverse_kinematics(arm,target-displacement,q0=seed,tolerance_m=tolerance,max_iterations=200)
        achieved = forward_kinematics(arm,ik.q).tool_position()+displacement
        residual = float(np.linalg.norm(achieved-target))
        within = arm.within_limits(ik.q,tol=0.)
        reached = residual <= tolerance and within
        target_radius=float(np.linalg.norm(target-center))
        excess=target_radius-radius
        if reached:
            status="recovered"
        elif excess > tolerance:
            status="outside_reach_bound"
            outside.append(name)
        else:
            status="unresolved"
            unresolved.append(name)
        rows[name] = dict(status=status,target_distance_from_bound_center_m=target_radius,
                          reach_bound_excess_m=max(0.,excess),target_world_m=target.tolist(),
                          achieved_world_m=achieved.tolist(),residual_m=residual,within_joint_limits=within,
                          seed_angles_rad=seed,solution_angles_rad=ik.q.tolist(),iterations=ik.iterations,
                          solver_converged=ik.converged,hit_joint_limits=ik.hit_limits)
    evaluated = {name:row for name,row in rows.items() if "residual_m" in row}
    worst = max(evaluated,key=lambda name:evaluated[name]["residual_m"],default=None)
    return dict(mount_lift_m=lift,position_tolerance_m=tolerance,max_iterations=200,poses=rows,
                unresolved_poses=unresolved,outside_reach_bound_poses=outside,invalid_stroke_poses=skipped,
                reach_bound_center_world_m=center.tolist(),reach_bound_radius_m=radius,
                all_endpoints_recovered=not skipped and not unresolved and not outside,
                largest_residual_pose=worst,largest_residual_m=evaluated[worst]["residual_m"] if worst is not None else None)


def _layout_structure(arm, ik, load, material, stress_limit, bending_limit, tcp):
    poses, skipped, worst = {}, [], {}
    has_limits = any(v is not None for v in (stress_limit,bending_limit,tcp))
    for name,row in ik["poses"].items():
        if row["status"] != "recovered":
            skipped.append(name)
            continue
        response = beam_response(arm,{name:row["solution_angles_rad"]},material,load["payload_kg"],load["tool_mass_kg"],
                                 load["tool_com_m"],payload_com_m=load["payload_com_m"],root_corners=True)
        corners = response["root_corner_stresses_pa"][name]["forearm"]
        corner = max(corners,key=lambda key:abs(corners[key]))
        stress = dict(peak_pa=abs(corners[corner]),signed_pa=corners[corner],corner=corner)
        if stress_limit is not None:
            stress.update(forearm_stress_check(response,stress_limit))
        bending = response["tool_bending"]
        tip = dict(peak_m=bending["peak_m"],displacement_tool_m=bending["poses"][name]["displacement_tool_m"])
        if bending_limit is not None:
            tip.update(limit_m=bending_limit,headroom_m=bending_limit-tip["peak_m"],passes=tip["peak_m"]<=bending_limit)
        measures = dict(forearm_root_normal_stress=stress,tool_origin_bending=tip)
        if tcp is not None:
            measures["tcp_bending"] = _tcp_bending_check(bending["poses"],tcp[:3],float(tcp[3]))
        for key,value in measures.items():
            units = "peak_pa" if key=="forearm_root_normal_stress" else "peak_m"
            if key not in worst or value[units] > worst[key][units]:
                worst[key] = dict(value,pose=name)
        poses[name] = dict(measures,passes=all(v.get("passes",True) for v in measures.values()) if has_limits else None)
    return dict(load=load,poses=poses,skipped_poses=skipped,worst=worst,
                all_starts_structurally_verified=(not skipped and all(p["passes"] for p in poses.values())) if has_limits else None)


def _layout_holding(arm, ik, load, density, ratings, reserve):
    poses, skipped, governing = {}, [], {}
    names = [joint.name for joint in arm.actuated_joints()]
    for name,row in ik["poses"].items():
        if row["status"] != "recovered":
            skipped.append(name)
            continue
        q = row["solution_angles_rad"]
        tool = forward_kinematics(arm,q).tool
        torque = joint_torques(arm,q,density)
        for mass,com in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
            point = transform_point(tool,load[com])
            torque -= position_jacobian(arm,q,point_world=point).T @ (load[mass]*gravity_vector())
        joints = {}
        for joint,demand,rating in zip(names,torque,ratings,strict=True):
            required = minimum_holding_rating(abs(float(demand)),reserve)
            joints[joint] = dict(signed_holding_nm=float(demand),minimum_rating_nm=required,rating_nm=float(rating),
                                  headroom_nm=float(rating)-required,passes=bool(rating>=required))
            if joint not in governing or governing[joint]["minimum_rating_nm"] < required:
                governing[joint] = dict(pose=name,**joints[joint])
        poses[name] = dict(joints=joints,passes=all(r["passes"] for r in joints.values()))
    return dict(load=load,reserve_fraction=reserve,poses=poses,governing_by_joint=governing,skipped_poses=skipped,
                evaluated_poses_pass=all(p["passes"] for p in poses.values()) if poses else None,
                all_starts_holding_verified=not skipped and all(p["passes"] for p in poses.values()))


def _coupled_output_ratings(names,gravity,columns,ranges,reserve,ratings):
    corners = list(product(*(sorted(set(bounds)) for bounds in ranges.values())))
    rows = {}
    for i,name in enumerate(names):
        weights = [Fraction(v) for v in columns[i]]
        loads = [Fraction(gravity[i])+sum(c*Fraction(a) for c,a in zip(weights,corner,strict=True)) for corner in corners]
        peak = max(map(abs,loads))
        required = minimum_holding_rating(peak,reserve)
        rows[name] = dict(gravity_nm=gravity[i],inertia_coefficients_kg_m2=dict(zip(ranges,columns[i].tolist())),
                          minimum_output_nm=float(min(loads)),maximum_output_nm=float(max(loads)),peak_nm=float(peak),
                          governing_combinations=[dict(accelerations_rad_s2=dict(zip(ranges,corner)),signed_output_nm=float(load))
                                                  for corner,load in zip(corners,loads,strict=True) if abs(load)==peak],
                          minimum_rating_nm=required,current_rating_nm=float(ratings[i]),upgrade_nm=max(0.,required-float(ratings[i])),
                          passes=bool(ratings[i]>=required))
    return dict(joints=rows,current_ratings_pass=all(row["passes"] for row in rows.values()))


def _size_layout_interval(cases, selected=None):
    """Size one acceleration or a common scale on the complete acceleration box."""
    uniform = selected is None
    if uniform:
        requested = [0.,1.]
        unit = "scale"
        report = dict(requested_scale=requested)
    else:
        requested = cases[0][1]["joint_acceleration_ranges_rad_s2"][selected]
        unit = "rad_s2"
        report = dict(joint=selected,requested_rad_s2=requested)
    lower_key,upper_key = "minimum_"+unit,"maximum_"+unit
    report[lower_key] = report[upper_key] = None
    skipped = sorted({p for _, case in cases for p in case["skipped_poses"]})
    if skipped or any(not case["poses"] for _, case in cases):
        return dict(report, status="unassessed_poses", feasible=None, skipped_poses=skipped)
    low, high = map(Fraction, requested)
    ids, biases, slopes, caps = [0], [-(low+high)/2], [1], [(high-low)/2]
    witnesses = [dict(constraint="requested_range")]
    for stock, case in cases:
        ranges = case["joint_acceleration_ranges_rad_s2"]
        others = [joint for joint in ranges if joint != selected]
        for pose, sample in case["poses"].items():
            for output, row in sample["joints"].items():
                coeff = row.get("inertia_coefficients_kg_m2")
                if coeff is None:
                    coeff = {case["moving_joint"]: row["inertia_column_kg_m2"]}
                for corner in product(*(sorted(set(ranges[j])) for j in others)):
                    inertial = sum(Fraction(coeff[j])*Fraction(a) for j,a in zip(others,corner))
                    gravity = Fraction(row["gravity_nm"])
                    bias, slope = (gravity,inertial) if uniform else (gravity+inertial,coeff[selected])
                    ids.append(len(witnesses))
                    biases.append(bias)
                    slopes.append(slope)
                    caps.append(Fraction(row["current_rating_nm"])*(1-Fraction(case["reserve_fraction"])))
                    witness = dict(stock,constraint="output_rating",pose=pose,output_joint=output)
                    key = "unscaled_accelerations_rad_s2" if uniform else "other_accelerations_rad_s2"
                    witness[key] = dict(zip(others,corner))
                    witnesses.append(witness)
    result = _rated_interval(ids,biases,slopes,caps,unit)
    for key in ("feasible",lower_key,upper_key):
        report[key] = result[key]
    for key, src in (("lower_witness","lower_limiting_joints"),("upper_witness","upper_limiting_joints"),
                     ("constant_overload","constant_overloads")):
        if result[src]:
            report[key] = witnesses[result[src][0]]
    report["status"] = ("infeasible" if not result["feasible"] else
                        "full_request" if [report[lower_key],report[upper_key]] == list(requested)
                        else "limited")
    return report


def _layout_startup(arm,ik,holding,density,ratings,reserve,axis,accelerations,additional=None,size_joint=None,size_scale=False,stress_limit=None,tcp_limit=None):
    names = [j.name for j in arm.actuated_joints()]
    ranges = {names[axis]:list(accelerations),**(additional or {})}
    axes = [names.index(joint) for joint in ranges]
    load = holding["load"]
    poses,governing = {},{}
    for name,static in holding["poses"].items():
        q = np.asarray(ik["poses"][name]["solution_angles_rad"])
        columns = mass_matrix(arm,q,density)[:,axes].copy()
        frame = forward_kinematics(arm,q).tool
        for mass,com in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
            jac = position_jacobian(arm,q,point_world=transform_point(frame,load[com]))
            columns += load[mass]*(jac.T@jac[:,axes])
        gravity = [static["joints"][j]["signed_holding_nm"] for j in names]
        if additional:
            case = _coupled_output_ratings(names,gravity,columns,ranges,reserve,ratings)
        else:
            case = _size_output_ratings(names,gravity,columns[:,0],accelerations,reserve,ratings)
        for i,joint in enumerate(names):
            row = case["joints"][joint]
            if not additional:
                row.update(gravity_nm=gravity[i],inertia_column_kg_m2=float(columns[i,0]))
            if joint not in governing or row["minimum_rating_nm"]>governing[joint]["minimum_rating_nm"]:
                governing[joint] = dict(pose=name,**row)
        if stress_limit is not None:
            case["forearm_root_stress"] = forearm_startup_stress(arm,q,density,load,ranges)
        if tcp_limit is not None:
            case["tcp_bending"] = startup_tcp_bending(arm,q,get_material(arm.material_id),load,ranges,tcp_limit[:3])
        poses[name] = case
    result = dict(moving_joint=names[axis],speed_rad_s=0.,acceleration_range_rad_s2=list(accelerations),joint_acceleration_ranges_rad_s2=ranges,
                reserve_fraction=reserve,poses=poses,governing_by_joint=governing,skipped_poses=holding["skipped_poses"],
                all_starts_startup_verified=not holding["skipped_poses"] and all(r["current_ratings_pass"] for r in poses.values()))
    for metric,unit,limit in (("forearm_root_stress","pa",stress_limit),("tcp_bending","m",tcp_limit[3] if tcp_limit else None)):
        if limit is None:
            continue
        key = "peak_"+unit
        worst = max((dict(pose=name,**case[metric]) for name,case in poses.items()),
                    key=lambda row:row[key],default=None)
        result[metric] = {"limit_"+unit:limit,"worst":worst,"headroom_"+unit:limit-worst[key] if worst else None,
                          "all_starts_verified":bool(worst and not holding["skipped_poses"] and worst[key]<=limit)}
        if metric=="tcp_bending":
            result[metric]["tcp_local_m"] = list(tcp_limit[:3])
    if size_joint is not None:
        result["requested_joint_interval"] = _size_layout_interval([({},result)],size_joint)
    if size_scale:
        result["acceleration_scale_interval"] = _size_layout_interval([({},result)])
    return result


def _joint_spare_nm(record):
    return Fraction(record["rating_nm"])-Fraction(record["required_rating_nm"])


def _startup_stock_selection(study, startup_stress_limit, startup_tcp):
    """Rank nominal mass only after every required wall and pose check passes."""
    missing = [name for name,supplied in (
        ("static_forearm_stress",study["stress_limit_supplied"]),
        ("static_bending",study["bending_limit_supplied"]),
        ("startup_forearm_stress",startup_stress_limit is not None),
        ("startup_tcp_bending",startup_tcp is not None)) if not supplied]
    candidates = []
    for option in study["options"]:
        walls = {"nominal":option,**option["endpoints"]}
        failures = []
        if study["geometry_status"]!="feasible":
            failures.append(dict(check="endpoint_geometry",status=study["geometry_status"]))
        skipped = sorted({pose for case in walls.values() for pose in case["skipped_poses"]})
        if skipped:
            failures.append(dict(check="unassessed_poses",poses=skipped))
        # Keep the worst margin per failed static criterion across the three walls.
        static = {}
        for label,case in walls.items():
            for name,metric in case["structural_peaks"].items():
                if "passes" in metric and not metric["passes"]:
                    field = "headroom_pa" if "headroom_pa" in metric else "headroom_m"
                    if name not in static or metric[field]<static[name][field]:
                        static[name] = dict(check="static_"+name,stock=label,wall_m=case["wall_m"],
                                            pose=metric["pose"],**{field:metric[field]})
            for joint,metric in case["holding_by_joint"].items():
                if not metric["passes"] and (joint not in static or metric["headroom_nm"]<static[joint]["headroom_nm"]):
                    static[joint] = dict(check="static_joint_holding",joint=joint,stock=label,wall_m=case["wall_m"],
                                         pose=metric["pose"],headroom_nm=metric["headroom_nm"])
        failures.extend(static.values())
        torque = []
        for joint,metric in option["startup_governing_by_joint_across_walls"].items():
            required,rating = metric["minimum_rating_nm"],metric["current_rating_nm"]
            record = dict(check="startup_joint_output",joint=joint,required_rating_nm=required,rating_nm=rating,
                          headroom_nm=rating-required,stock=metric["stock"],wall_m=metric["wall_m"],pose=metric["pose"])
            if "governing_combinations" in metric:
                record["governing_combinations"] = metric["governing_combinations"]
            else:
                record["governing_accelerations_rad_s2"] = metric["governing_accelerations_rad_s2"]
            torque.append(record)
        failures.extend(entry for entry in torque if entry["headroom_nm"]<0)
        def utilization(entry):
            rating,required = entry["rating_nm"],entry["required_rating_nm"]
            return (rating==0 and required>0,Fraction(required)/Fraction(rating) if rating else 0)
        governing = max(torque,key=utilization,default=None)
        candidate = dict(nominal_wall_m=option["wall_m"],nominal_forearm_mass_kg=option["forearm_mass_kg"],
                         governing_startup_joint=governing,rejection_reasons=failures,
                         least_startup_joint_headroom=min(torque,key=_joint_spare_nm)
                             if len(torque)==6 and not skipped else None)
        candidate["startup_rating_witnesses_by_joint"] = {r["joint"]:r for r in torque} if len(torque)==6 and not skipped else {}
        for name,unit in (("forearm_root_stress","pa"),("tcp_bending","m")):
            metric = option.get("startup_"+name+"_across_walls")
            if metric is None or metric["worst"] is None:
                continue
            witness = metric["worst"]
            entry = dict(check="startup_"+name,stock=witness["stock"],wall_m=witness["wall_m"],pose=witness["pose"],
                         accelerations_rad_s2=witness["accelerations_rad_s2"])
            for field in ("peak_","limit_","headroom_"):
                key = field+unit
                entry[key] = witness[key] if field=="peak_" else metric[key]
            candidate["governing_startup_"+name] = entry
            if metric["headroom_"+unit]<0:
                failures.append(entry)
        candidate["passes"] = None if missing else (
            option["wall_m"] in study["static_and_startup_verified_nominal_walls_m"])
        candidates.append(candidate)
    candidates.sort(key=lambda row:(row["nominal_forearm_mass_kg"],row["nominal_wall_m"]))
    selected = next((row for row in candidates if row["passes"]),None)
    return dict(status="incomplete_requirements" if missing else ("selected" if selected else "no_match"),
                missing_requirements=missing,candidates=candidates,
                selected_nominal_wall_m=selected["nominal_wall_m"] if selected else None,
                selected_nominal_forearm_mass_kg=selected["nominal_forearm_mass_kg"] if selected else None)


def _layout_wall_study(arm,ik,load,material,ratings,reserve,stress_limit,bending_limit,tcp,deviations,geometry_status,startup=None):
    stock = arm.link("forearm").genome.section
    original = Section(stock.outer_height_m,stock.outer_width_m,stock.wall_thickness_m)
    cache = {}
    def evaluate(wall):
        if wall not in cache:
            section = Section(stock.outer_height_m,stock.outer_width_m,wall)
            _section_changes({"forearm":original},{"forearm":section})
            design = arm.model_copy(deep=True)
            link = design.link("forearm")
            link.genome = section.genome(arm.material_id)
            holding = _layout_holding(design,ik,load,material.density_kg_m3,ratings,reserve)
            structure = _layout_structure(design,ik,load,material,stress_limit,bending_limit,tcp)
            cache[wall] = dict(wall_m=wall,forearm_mass_kg=link.mass_kg(material.density_kg_m3),
                               eligible=holding["all_starts_holding_verified"] and structure["all_starts_structurally_verified"] is not False,
                               holding_passes=holding["all_starts_holding_verified"],structure_passes=structure["all_starts_structurally_verified"],
                               structural_peaks=structure["worst"],holding_by_joint=holding["governing_by_joint"],
                               skipped_poses=holding["skipped_poses"])
            if startup:
                cache[wall]["startup_torque"] = _layout_startup(design,ik,holding,material.density_kg_m3,ratings,reserve,*startup)
        return cache[wall]
    options = [_assess_wall_endpoints(evaluate,nominal,deviations) for nominal in sorted(deviations)]
    complete = stress_limit is not None and (bending_limit is not None or tcp is not None)
    for row in options:
        row["geometry_holding_stress_and_bending_verified"] = (
            complete and geometry_status=="feasible" and row["eligible"])
        if startup:
            worst = {}
            for label,case in {"nominal":row,**row["endpoints"]}.items():
                for joint,required in case["startup_torque"]["governing_by_joint"].items():
                    if joint not in worst or required["minimum_rating_nm"]>worst[joint]["minimum_rating_nm"]:
                        worst[joint] = dict(stock=label,wall_m=case["wall_m"],**required)
            size_joint,size_scale,startup_stress_limit,startup_tcp = startup[-4:]
            for metric,unit,limit in (("forearm_root_stress","pa",startup_stress_limit),
                                      ("tcp_bending","m",startup_tcp[3] if startup_tcp else None)):
                if limit is None:
                    continue
                key = "peak_"+unit
                walls = {"nominal":row,**row["endpoints"]}
                checks = [(label,case["wall_m"],case["startup_torque"][metric]) for label,case in walls.items()]
                peak = max((dict(stock=label,wall_m=wall,**check["worst"]) for label,wall,check in checks
                            if check["worst"]),key=lambda r:r[key],default=None)
                row["startup_"+metric+"_across_walls"] = {"limit_"+unit:limit,"worst":peak,
                    "headroom_"+unit:limit-peak[key] if peak else None,
                    "all_starts_verified":all(check["all_starts_verified"] for _,_,check in checks)}
            if size_joint is not None or size_scale:
                cases = [(dict(stock=label,wall_m=case["wall_m"]),case["startup_torque"])
                         for label,case in {"nominal":row,**row["endpoints"]}.items()]
                if size_joint is not None:
                    row["common_startup_joint_interval"] = _size_layout_interval(cases,size_joint)
                if size_scale:
                    row["common_startup_acceleration_scale_interval"] = _size_layout_interval(cases)
            row["startup_governing_by_joint_across_walls"] = worst
            row["startup_all_walls_verified"] = all(r["startup_torque"]["all_starts_startup_verified"]
                                                     for r in (row,*row["endpoints"].values()))
    result = dict(options=options,geometry_status=geometry_status,stress_limit_supplied=stress_limit is not None,
                bending_limit_supplied=bending_limit is not None or tcp is not None,
                passing_nominal_walls_m=[row["wall_m"] for row in options if row["eligible"]],
                fully_verified_nominal_walls_m=[row["wall_m"] for row in options if row["geometry_holding_stress_and_bending_verified"]])
    if startup:
        result["static_and_startup_verified_nominal_walls_m"] = [r["wall_m"] for r in options
            if r["geometry_holding_stress_and_bending_verified"] and r["startup_all_walls_verified"]
            and (startup[-2] is None or r["startup_forearm_root_stress_across_walls"]["all_starts_verified"])
            and (startup[-1] is None or r["startup_tcp_bending_across_walls"]["all_starts_verified"])]
        result["startup_stock_selection"] = _startup_stock_selection(result,startup[-2],startup[-1])
    return result


def _load_json_mapping(path):
    if path is None:
        return None
    def unique(pairs):
        data = dict(pairs)
        if len(data)!=len(pairs):
            raise ValueError("Duplicate name in layout or load mapping")
        return data
    with open(path,encoding="utf-8") as stream:
        data = json.load(stream,object_pairs_hook=unique)
    if not isinstance(data,dict):
        raise ValueError("Expected a named JSON mapping")
    return data


def _changed_forearm_length(arm,delta):
    candidate = arm.model_copy(deep=True)
    candidate.link("forearm").length_m += delta
    wrist = candidate.joint("j4_wrist_roll")
    origin = wrist.origin_transform().copy()
    origin[0,3] += delta
    wrist.origin = origin.tolist()
    return candidate


def _forearm_length_candidates(arm,axis,poses,travel_check,lift,baseline,deltas,floor_ik=None):
    targets = {name:row["target_world_m"] for name,row in baseline["poses"].items() if "target_world_m" in row}
    initial_length = arm.link("forearm").length_m
    options = []
    for delta in sorted(deltas):
        candidate = _changed_forearm_length(arm,delta)
        length = candidate.link("forearm").length_m
        origin = candidate.joint("j4_wrist_roll").origin_transform()
        reach = _mount_lift_reach(candidate,axis,poses,travel_check,lift,original_targets=targets)
        if floor_ik is not None:
            reach.update(floor_ik(candidate,reach))
        options.append(dict(length_change_m=delta,forearm_length_m=length,wrist_origin_forearm_m=origin[:3,3].tolist(),
                            endpoint_reach=reach))
    return dict(original_forearm_length_m=initial_length,candidates=options,
                length_changes_recovering_all_m=[row["length_change_m"] for row in options if row["endpoint_reach"]["all_endpoints_recovered"]])


def _rest_to_rest(travel, speeds, accelerations):
    result = dict(travel_rad=travel, feasible=False, minimum_time_s=None)
    low,high = speeds["minimum_rad_s"],speeds["maximum_rad_s"]
    if not speeds["feasible"] or not low <= 0 <= high:
        return dict(result, reason="rest_speed_excluded")
    if travel == 0:
        return dict(result, feasible=True, profile="stationary", minimum_time_s=0., peak_speed_rad_s=0.,
                    acceleration_time_s=0., cruise_time_s=0., deceleration_time_s=0.)
    direction = 1 if travel > 0 else -1
    vmax = high if direction > 0 else -low
    if vmax <= 0:
        return dict(result, reason="travel_direction_excluded")
    a,b = (accelerations[1],-accelerations[0]) if direction > 0 else (-accelerations[0],accelerations[1])
    if min(a,b) <= 0:
        return dict(result, reason="acceleration_or_deceleration_unavailable")
    # Compare the exact ramp distance at the cap to avoid a spurious cruise at equality.
    distance = Fraction(abs(travel))
    ramp_factor = (1/Fraction(a) + 1/Fraction(b))/2
    ramp_distance = Fraction(vmax)**2*ramp_factor
    if ramp_distance < distance:
        profile, peak, cruise = "trapezoidal", vmax, float((distance-ramp_distance)/Fraction(vmax))
    else:
        profile, peak, cruise = "triangular", _speed_bound(distance/ramp_factor,lower=False), 0.
    t1,t2 = peak/a,peak/b
    return dict(result, feasible=True, profile=profile, peak_speed_rad_s=float(direction*peak),
                acceleration_time_s=float(t1), cruise_time_s=cruise, deceleration_time_s=float(t2),
                minimum_time_s=float(t1+cruise+t2))


def _common_motor_peaks(rows, joint, speeds, accelerations, ratios, rotor, reserve, transfer, curve=None, braking_curve=None, braking_power_limit_w=None, travel_rad=None):
    # The driven axis has zero centripetal torque about its own rotation axis.
    # At nonzero speed only its sign changes the transfer mode.
    speed_sites = sorted(set(speeds) | ({0.} if speeds[0] <= 0 <= speeds[1] else set()))
    alpha_sites = sorted(set(accelerations) | ({0.} if accelerations[0] <= 0 <= accelerations[1] else set()))
    candidates = []
    for ratio in sorted(ratios):
        peak = -1.
        witness = worst_curve = worst_brake = primary_failure = None
        absorbed_w, power_witness = Fraction(0), None
        directional_loads = {}
        for pose, name, gravity, velocity, inertia, _ in rows:
            if name != joint:
                continue
            for speed in speed_sites:
                for alpha in alpha_sites:
                    output = float(gravity + velocity*Fraction(speed)**2 + inertia*Fraction(alpha))
                    point = _motor_point(output, alpha, speed, ratio, rotor, float(inertia), transfer)
                    shaft_speed = float(ratio*speed)
                    shaft_power = Fraction(ratio)*Fraction(speed)*Fraction(point["motor_nm"])
                    if not math.isfinite(shaft_power):
                        raise ValueError("Nonfinite shaft mechanical power")
                    if -shaft_power > absorbed_w:
                        absorbed_w = -shaft_power
                        power_witness = dict(pose=pose, joint_speed_rad_s=float(speed), shaft_speed_rad_s=shaft_speed,
                                             signed_power_w=float(shaft_power), **point)
                    if braking_power_limit_w is not None and shaft_power < 0:
                        direction = -1 if speed < 0 else 1
                        coefficient = abs(Fraction(ratio)*Fraction(point["motor_nm"]))
                        if direction not in directional_loads or coefficient > directional_loads[direction][0]:
                            directional_loads[direction] = (coefficient, dict(pose=pose, acceleration_rad_s2=float(alpha),
                                    motor_nm=point["motor_nm"], watts_per_joint_rad_s=float(coefficient)))
                    if curve is not None:
                        braking = (speed < 0 and point["motor_nm"] > 0) or (speed > 0 and point["motor_nm"] < 0)
                        active = braking_curve if braking and braking_curve is not None else curve
                        check, available, required = _shaft_curve_check(active,ratio,speed,point,reserve)
                        check["rating_curve"] = "braking" if braking and braking_curve is not None else "primary"
                        check["motor_power_mode"] = ("stationary" if speed == 0 else "braking" if braking
                                                    else "driving" if point["motor_nm"] != 0 else "zero_torque")
                        # Missing speed coverage takes precedence over torque slack.
                        key = (check["spare_nm"] is not None, check["spare_nm"] or 0.)
                        evidence = dict(**check, pose=pose, joint_speed_rad_s=float(speed),
                                        shaft_speed_rad_s=float(ratio*speed), **point)
                        if worst_curve is None or key < worst_curve[0]:
                            worst_curve = (key, evidence)
                        if braking_curve is not None:
                            if braking:
                                # A negative-power load always has nonzero demand. A zero
                                # rating cannot serve it under any nonnegative reduction.
                                if available is None:
                                    brake_key = (0, 0)
                                elif available == 0:
                                    brake_key = (1, 0)
                                else:
                                    brake_key = (2, 1-required/available)
                                if worst_brake is None or brake_key < worst_brake[0]:
                                    worst_brake = (brake_key,evidence)
                            elif not check["passes"] and (primary_failure is None or key < primary_failure[0]):
                                primary_failure = (key,evidence)
                    if abs(point["motor_nm"]) > peak:
                        peak = abs(point["motor_nm"])
                        witness = dict(pose=pose, joint_speed_rad_s=float(speed),
                                       shaft_speed_rad_s=float(ratio*speed), **point)
        top_speed = max(abs(v) for v in speed_sites)
        candidates.append(dict(ratio=ratio, peak_motor_nm=peak, minimum_motor_rating_nm=minimum_holding_rating(peak,reserve),
                               torque_witness=witness, peak_speed_magnitude_rad_s=float(ratio*top_speed),
                               peak_speed_joint_speeds_rad_s=[float(v) for v in speed_sites if abs(v)==top_speed]))
        power = dict(peak_w=float(absorbed_w), braking_observed=power_witness is not None, witness=power_witness)
        if braking_power_limit_w is not None:
            power.update(limit_w=braking_power_limit_w, spare_w=float(Fraction(braking_power_limit_w)-absorbed_w),
                         passes=absorbed_w <= braking_power_limit_w,
                         power_only_speed_interval=_power_limited_speeds(speeds,braking_power_limit_w,directional_loads))
        if travel_rad is not None:
            power["power_only_rest_to_rest"] = _rest_to_rest(travel_rad,power["power_only_speed_interval"],accelerations)
        candidates[-1]["shaft_braking_power"] = power
        if curve is not None:
            candidates[-1]["shaft_curve_check"] = worst_curve[1]
        if braking_curve is not None:
            candidates[-1]["braking_derating"] = _braking_allowance(
                worst_brake, primary_failure[1] if primary_failure else None)
    result = dict(joint=joint, rotor_inertia_kg_m2=rotor, reserve_fraction=reserve,
                speed_range_rad_s=list(speeds),acceleration_range_rad_s2=list(accelerations),
                transmission=dict(zip(("driving_efficiency","backdriving_efficiency","holding_torque_factor"),
                                      transfer or (1.,1.,1.),strict=True)),candidates=candidates)
    if curve is not None:
        result.update(shaft_curve_speed_rad_s_torque_nm=curve.tolist(),
                      ratios_within_curve=[r["ratio"] for r in candidates if r["shaft_curve_check"]["passes"]])
    if braking_curve is not None:
        result["braking_curve_speed_rad_s_torque_nm"] = braking_curve.tolist()
    return result


def _rank_drive_combinations(motor, output_sizing):
    failed = output_sizing["joints_requiring_upgrade"]
    ranked = []
    for row in motor["candidates"]:
        check = row["shaft_curve_check"]
        row["combination_passes"] = check["passes"] and row["shaft_braking_power"].get("passes",True) and not failed
        if row["combination_passes"]:
            ranked.append(dict(ratio=row["ratio"], worst_torque_headroom_nm=check["spare_nm"]))
    ranked.sort(key=lambda r:(-r["worst_torque_headroom_nm"],r["ratio"]))
    return dict(all_joint_outputs_pass=not failed, joints_requiring_upgrade=failed,
                ranked_eligible=ranked, passes=bool(ranked),
                highest_headroom_ratios=[r["ratio"] for r in ranked
                                         if r["worst_torque_headroom_nm"] == ranked[0]["worst_torque_headroom_nm"]])


def _startup_motor_ratios(gravity, inertia, accelerations, ratios, rotor, reserve, rating=None, speed=None, transfer=None):
    rows = []
    for ratio in sorted(ratios):
        endpoints = []
        sites = list(dict.fromkeys(accelerations))
        if transfer is not None and accelerations[0] < 0 < accelerations[1]:
            sites.append(0.)
        for alpha in sites:
            output = gravity + inertia*alpha
            reading = _motor_point(output, alpha, 0., ratio, rotor, inertia, transfer)
            endpoints.append(reading)
        peak = max(abs(e["motor_nm"]) for e in endpoints)
        row = dict(ratio=ratio, endpoints=[e for e in endpoints if e["acceleration_rad_s2"] in accelerations],
                   peak_motor_nm=peak, minimum_motor_rating_nm=minimum_holding_rating(peak,reserve),
                   governing_accelerations_rad_s2=[e["acceleration_rad_s2"] for e in endpoints if abs(e["motor_nm"]) == peak])
        if transfer is not None and accelerations[0] < 0 < accelerations[1]:
            row["holding_at_zero"] = endpoints[-1]
        rows.append(row)
    best = min(row["peak_motor_nm"] for row in rows)
    result = dict(rotor_inertia_kg_m2=rotor, reserve_fraction=reserve, candidates=rows,
                  lowest_peak_ratios=[row["ratio"] for row in rows if row["peak_motor_nm"] == best])
    if transfer is not None:
        result["transmission"] = dict(driving_efficiency=transfer[0], backdriving_efficiency=transfer[1],
                                      holding_torque_factor=transfer[2])
    if rating is not None or speed is not None:
        for row in rows:
            failures = []
            if rating is not None:
                needed = row["minimum_motor_rating_nm"]
                row["startup_torque_check"] = dict(rating_nm=rating, rating_headroom_nm=rating-needed,
                                                   passes=rating >= needed)
                if rating < needed:
                    failures.append("startup_torque")
            if speed is not None:
                required_joint, cap = speed
                ratio = row["ratio"]
                demand = DriveDemand(0., required_joint, 0., inertia)
                shaft_speed = motor_speed_rad_s(demand, ratio)
                passes = Fraction(required_joint)*Fraction(ratio) <= Fraction(cap)
                row["speed_check"] = dict(required_joint_rad_s=required_joint, limit_rad_s=cap,
                                          required_motor_rad_s=shaft_speed if math.isfinite(shaft_speed) else None,
                                          passes=passes)
                if not passes:
                    failures.append("speed")
            row.update(passes=not failures, failed_checks=failures)
        result["feasible_ratios"] = [row["ratio"] for row in rows if row["passes"]]
        if rating is not None and speed is not None:
            torque_needs = {r["ratio"]:r["minimum_motor_rating_nm"] for r in rows if r["speed_check"]["passes"]}
            speed_needs = {}
            for r in rows:
                if r["startup_torque_check"]["passes"]:
                    exact = Fraction(speed[0])*Fraction(r["ratio"])
                    if exact <= np.finfo(float).max:
                        value = float(exact)
                        speed_needs[r["ratio"]] = math.nextafter(value, math.inf) if value < exact else value
            result["single_limit_upgrades"] = dict(
                motor_rating_nm=_single_limit_upgrade(torque_needs, rating),
                motor_speed_cap_rad_s=_single_limit_upgrade(speed_needs, speed[1]))

    return result


def _probe_length_interval(bending_rows, axis, limit):
    lower, upper = 0., math.inf
    lower_pose = upper_pose = None
    for pose,row in bending_rows.items():
        bias = np.asarray(row["displacement_tool_m"])
        slope = np.cross(row["rotation_tool_rad"], axis)
        interval = _line_sphere_interval(bias, slope, limit)
        if interval is None:
            return dict(feasible=False, minimum_m=None, maximum_m=None, infeasible_pose=pose)
        if interval[0] > lower:
            lower, lower_pose = interval[0], pose
        if interval[1] < upper:
            upper, upper_pose = interval[1], pose
    feasible = lower <= upper
    return dict(feasible=feasible, minimum_m=lower if feasible else None,
                maximum_m=upper if feasible and math.isfinite(upper) else None,
                lower_pose=lower_pose, upper_pose=upper_pose)


def _common_probe_length(option):
    stock = {"nominal":option, **option.get("endpoints", {})}
    intervals = {name:row["probe_length_interval"] for name,row in stock.items()}
    empty = {name:row for name,row in intervals.items() if not row["feasible"]}
    if empty:
        return dict(feasible=False, minimum_m=None, maximum_m=None, empty_stock=[
            dict(stock=name, wall_m=stock[name]["wall_m"], interval=row) for name,row in empty.items()])
    low = max(row["minimum_m"] for row in intervals.values())
    high = min((row["maximum_m"] for row in intervals.values() if row["maximum_m"] is not None), default=None)
    compatible = high is None or low <= high
    result = dict(feasible=compatible, minimum_m=low if compatible else None,
                  maximum_m=high if compatible else None)
    for side, field, bound in (("lower","minimum_m",low), ("upper","maximum_m",high)):
        result[side+"_witnesses"] = [
            dict(stock=name, wall_m=stock[name]["wall_m"], pose=row[side+"_pose"], bound_m=bound)
            for name,row in intervals.items() if bound is not None and row[field] == bound and row[side+"_pose"] is not None]
    return result


def startup_torque(pose_rad, joint, acceleration_rad_s2, *, payload_kg=0., payload_com_m=(0.,0.,0.), tool_mass_kg=0., tool_com_m=(0.,0.,0.), ratio=None, section_overrides=None, limits_nm=None,
                   acceleration_range_rad_s2=None, rating_reserve=0., motor_ratios=None, rotor_inertia_kg_m2=None, shaft_curve=None, shaft_braking_curve=None, braking_power_limit_w=None, travel_rad=None, tip_floor_height_m=None, stroke_envelope_links=None, attachment_boxes=None, size_floor_travel=False, floor_clearance_m=0., mount_lift_reach_m=None, forearm_length_changes_m=None, floor_aware_endpoint_ik=False, endpoint_orientation_tolerance_rad=None, attachment_layouts=None, attachment_layout_loads=None, layout_forearm_wall_cases_m=None, layout_startup_torque=False, layout_joint_accelerations=None, size_layout_acceleration=None, size_layout_acceleration_scale=False, layout_startup_forearm_stress_limit_pa=None, layout_startup_tcp_bending_limit=None,
                   motor_rating_nm=None, motor_speed_check_rad_s=None, transmission=None, running_point=None, output_speed_rad_s=None, speed_range_rad_s=None, additional_poses=None, interior_samples=0, gravity_structure=False,
                   forearm_stress_limit_pa=None, tool_bending_limit_m=None, forearm_walls_m=None, forearm_wall_deviations_m=None, export_selected_directory=None, tcp_bending_limit=None, probe_length_limit=None):
    for label, limit in (("Forearm stress", forearm_stress_limit_pa), ("Tool bending", tool_bending_limit_m)):
        if limit is not None and (not math.isfinite(limit) or limit < 0):
            raise ValueError(f"{label} limit must be finite and nonnegative")
    if tcp_bending_limit is not None:
        tcp = np.asarray(tcp_bending_limit, dtype=float)
        if tcp.shape != (4,) or not np.isfinite(tcp).all() or tcp[3] < 0:
            raise ValueError("TCP bending check needs three finite local coordinates and a nonnegative finite limit")
    if probe_length_limit is not None:
        probe = np.asarray(probe_length_limit, dtype=float)
        if probe.shape != (4,) or not np.isfinite(probe).all() or probe[3] < 0 or not np.any(probe[:3]):
            raise ValueError("Probe length needs a finite nonzero tool-local direction and nonnegative finite tolerance")
        unit_axis = probe[:3] / max(abs(probe[:3]))
        unit_axis /= math.hypot(*unit_axis)
    if export_selected_directory is not None and forearm_walls_m is None:
        raise ValueError("Selected-stock export requires a forearm gauge catalog")
    sections = starting_sections()
    gauge_sections = {}
    if forearm_walls_m is not None:
        if (limits_nm is None or speed_range_rad_s is None or
                (forearm_stress_limit_pa is None and tool_bending_limit_m is None and tcp_bending_limit is None)):
            raise ValueError("Gauge selection needs output limits, motion ranges and a gravity stress or bending limit")
        if len(forearm_walls_m) == 0 or len(set(forearm_walls_m)) != len(forearm_walls_m):
            raise ValueError("Expected a nonempty list of distinct forearm wall thicknesses")
        if section_overrides is not None:
            _section_changes(sections, section_overrides)
        template = (sections | (section_overrides or {}))["forearm"]
        for wall in sorted(forearm_walls_m):
            section = Section(template.outer_height_m, template.outer_width_m, wall)
            _section_changes(sections, {"forearm":section})
            gauge_sections[wall] = section
    deviations = _wall_deviations(gauge_sections, forearm_wall_deviations_m)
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
    tool_com = np.asarray(tool_com_m, dtype=float)
    if not math.isfinite(tool_mass_kg) or tool_mass_kg < 0 or tool_com.shape != (3,) or not np.isfinite(tool_com).all():
        raise ValueError("Supply a finite nonnegative tool mass and three finite tool-local tool center coordinates")
    ratings = None if limits_nm is None else np.asarray(limits_nm, dtype=float)
    if ratings is not None and (ratings.shape != (len(names),) or not np.isfinite(ratings).all() or (ratings < 0).any()):
        raise ValueError("Supply six finite nonnegative joint output limits in N m")
    if acceleration_range_rad_s2 is not None:
        span = np.asarray(acceleration_range_rad_s2, dtype=float)
        if span.shape != (2,) or not np.isfinite(span).all() or span[0] > span[1]:
            raise ValueError("Expected two finite acceleration endpoints in ascending order")
    if speed_range_rad_s is not None:
        speed_span = np.asarray(speed_range_rad_s, dtype=float)
        if (acceleration_range_rad_s2 is None or speed_span.shape != (2,) or not np.isfinite(speed_span).all()
                or speed_span[0] > speed_span[1]):
            raise ValueError("Motion rectangle needs two ascending finite speeds and an acceleration range")
    poses = None
    if additional_poses is None and (type(interior_samples) is not int or interior_samples != 0):
        raise ValueError("Interior samples require additional named poses")
    if additional_poses is not None:
        if (not isinstance(additional_poses, dict) or not additional_poses or "primary" in additional_poses
                or speed_range_rad_s is None or ratings is None):
            raise ValueError("Additional named poses need motion ranges and output limits; 'primary' is reserved")
        waypoints = {"primary": q.tolist(), **additional_poses}
        poses = _sample_poses(arm, waypoints, interior_samples)
    if running_point is not None:
        if (ratio is None or len(running_point) != 2 or not all(math.isfinite(v) for v in running_point)
                or running_point[0] == 0 or running_point[1] < 0):
            raise ValueError("Running point needs --ratio, signed nonzero joint speed and nonnegative available shaft torque")
    if output_speed_rad_s is not None and not math.isfinite(output_speed_rad_s):
        raise ValueError("Output motion needs a finite signed joint speed")
    if not math.isfinite(rating_reserve) or not 0 <= rating_reserve < 1 or (rating_reserve and acceleration_range_rad_s2 is None and running_point is None and output_speed_rad_s is None):
        raise ValueError("Rating reserve must be in [0,1) and needs an acceleration range, running point or output motion case")
    if motor_ratios is not None or rotor_inertia_kg_m2 is not None:
        if (motor_ratios is None or len(motor_ratios) == 0 or acceleration_range_rad_s2 is None
                or any(not math.isfinite(v) or v < 1 for v in motor_ratios) or len(set(motor_ratios)) != len(motor_ratios)
                or rotor_inertia_kg_m2 is None or not math.isfinite(rotor_inertia_kg_m2) or rotor_inertia_kg_m2 < 0):
            raise ValueError("Motor ratio screening needs a signed acceleration range, finite nonnegative rotor inertia and one or more distinct ratios >= 1")
    if forearm_length_changes_m is not None:
        length = arm.link("forearm").length_m
        if (mount_lift_reach_m is None or not len(forearm_length_changes_m) or
                len(set(forearm_length_changes_m)) != len(forearm_length_changes_m) or
                any(not math.isfinite(length+d) or length+d <= 0 for d in forearm_length_changes_m)):
            raise ValueError("Forearm length study needs a mount lift and distinct finite changes yielding positive lengths")
    if mount_lift_reach_m is not None and (travel_rad is None or not math.isfinite(mount_lift_reach_m) or mount_lift_reach_m < 0):
        raise ValueError("Mount reach check needs signed travel and a finite nonnegative lift in metres")
    layout_boxes = {}
    if attachment_layouts is not None:
        if not floor_aware_endpoint_ik or not isinstance(attachment_layouts,dict) or not attachment_layouts:
            raise ValueError("Attachment layouts require floor-aware endpoint IK and a nonempty named layout mapping")
        for name, boxes in attachment_layouts.items():
            if not isinstance(name,str) or not name.strip() or not isinstance(boxes,(list,tuple)) or not boxes:
                raise ValueError("Each attachment layout requires a name and a nonempty box list")
            layout_boxes[name] = _attachment_geometry(boxes)
    if attachment_layout_loads is not None:
        if (not isinstance(attachment_layout_loads,dict) or not attachment_layout_loads or
                not set(attachment_layout_loads)<=set(layout_boxes)):
            raise ValueError("Provide explicit load records for known attachment layout names")
        for load in attachment_layout_loads.values():
            if not isinstance(load,dict) or set(load)!={"tool_mass_kg","tool_com_m","payload_kg","payload_com_m"}:
                raise ValueError("Each layout load requires tool and payload masses and both local centers")
            for mass,com in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
                center=np.asarray(load[com],dtype=float)
                if (not isinstance(load[mass],(int,float)) or not math.isfinite(load[mass]) or load[mass]<0 or
                        center.shape!=(3,) or not np.isfinite(center).all()):
                    raise ValueError("Layout loads require finite nonnegative masses and three finite center coordinates")
    if layout_startup_torque and (not attachment_layout_loads or acceleration_range_rad_s2 is None):
        raise ValueError("Layout startup checks require explicit layout loads and a signed acceleration range")
    additional_accelerations = {}
    if layout_joint_accelerations is not None:
        if not layout_startup_torque or not layout_joint_accelerations:
            raise ValueError("Additional acceleration ranges require layout startup torque screening")
        for name,low,high in layout_joint_accelerations:
            low,high = float(low),float(high)
            if name==joint or name not in names or name in additional_accelerations or not math.isfinite(low) or not math.isfinite(high) or low>high:
                raise ValueError("Additional accelerations need distinct other joints and ordered finite bounds")
            additional_accelerations[name] = [low,high]
    if layout_startup_tcp_bending_limit is not None:
        layout_startup_tcp_bending_limit = tuple(layout_startup_tcp_bending_limit)
        if (not layout_startup_torque or len(layout_startup_tcp_bending_limit)!=4 or
                not all(math.isfinite(v) for v in layout_startup_tcp_bending_limit) or layout_startup_tcp_bending_limit[3]<0):
            raise ValueError("Startup TCP bending requires layout startup, finite local XYZ and a nonnegative limit")
    if layout_startup_forearm_stress_limit_pa is not None and (not layout_startup_torque or
            not math.isfinite(layout_startup_forearm_stress_limit_pa) or layout_startup_forearm_stress_limit_pa<=0):
        raise ValueError("Layout startup forearm stress requires startup screening and a finite positive limit")
    if size_layout_acceleration_scale and not layout_startup_torque:
        raise ValueError("Uniform acceleration scaling requires layout startup torque screening")
    if size_layout_acceleration is not None and (not layout_startup_torque or
            size_layout_acceleration not in (joint,*additional_accelerations)):
        raise ValueError("Sized acceleration requires a joint with a requested layout startup range")
    wall_cases = {}
    if layout_forearm_wall_cases_m is not None:
        if (not attachment_layout_loads or not layout_forearm_wall_cases_m or
                any(len(row)!=3 for row in layout_forearm_wall_cases_m)):
            raise ValueError("Layout wall cases require explicit layout loads and nominal/minimum/maximum triples")
        wall_cases = _wall_deviations([row[0] for row in layout_forearm_wall_cases_m],layout_forearm_wall_cases_m)
    if endpoint_orientation_tolerance_rad is not None and (not floor_aware_endpoint_ik or
            not math.isfinite(endpoint_orientation_tolerance_rad) or not 0 <= endpoint_orientation_tolerance_rad <= math.pi):
        raise ValueError("Endpoint orientation tolerance requires floor-aware IK and a finite angle from zero through pi radians")
    if floor_aware_endpoint_ik and (mount_lift_reach_m is None or tip_floor_height_m is None or
                                  not math.isfinite(tip_floor_height_m+floor_clearance_m)):
        raise ValueError("Floor-aware endpoint IK requires a mount lift and finite floor plus clearance")
    if not math.isfinite(floor_clearance_m) or floor_clearance_m < 0 or (floor_clearance_m and not (size_floor_travel or floor_aware_endpoint_ik)):
        raise ValueError("Floor travel sizing needs a finite nonnegative clearance")
    if size_floor_travel and (tip_floor_height_m is None or travel_rad is None or not math.isfinite(tip_floor_height_m+floor_clearance_m)):
        raise ValueError("Floor travel sizing needs signed travel and a finite floor plus clearance")
    if attachment_boxes is not None:
        if travel_rad is None or not attachment_boxes:
            raise ValueError("Attachment boxes require signed travel and at least one named box")
        attachment_corners, attachment_dimensions = _attachment_geometry(attachment_boxes)
    if stroke_envelope_links is not None and (travel_rad is None or not stroke_envelope_links or
            len(set(stroke_envelope_links)) != len(stroke_envelope_links) or
            not set(stroke_envelope_links) <= {link.name for link in arm.links}):
        raise ValueError("Envelope stroke requires signed travel and distinct known link names")
    if tip_floor_height_m is not None and (travel_rad is None or not math.isfinite(tip_floor_height_m)):
        raise ValueError("Tool-tip floor height needs signed travel and a finite height in metres")
    if travel_rad is not None and (not math.isfinite(travel_rad) or braking_power_limit_w is None):
        raise ValueError("Rest-to-rest travel needs a finite signed angle and a shaft braking power cap")
    if braking_power_limit_w is not None and (poses is None or motor_ratios is None or
            not math.isfinite(braking_power_limit_w) or braking_power_limit_w < 0):
        raise ValueError("Shaft braking power cap needs sampled poses, motor ratios and a finite nonnegative limit in watts")
    if shaft_braking_curve is not None and shaft_curve is None:
        raise ValueError("A braking curve requires a primary shaft curve")
    def validated_curve(points):
        if points is None:
            return None
        curve = np.asarray(points,dtype=float)
        if (poses is None or motor_ratios is None or curve.ndim != 2 or curve.shape[1] != 2
                or len(curve) < 2 or not np.isfinite(curve).all() or curve[0,0] != 0
                or np.any(np.diff(curve[:,0]) <= 0) or np.any(curve[:,1] < 0)
                or np.any(np.diff(curve[:,1]) > 0)):
            raise ValueError("Shaft curve needs sampled poses, motor ratios and at least two finite speed/torque pairs from zero speed, strictly increasing speeds and nonincreasing nonnegative torque")
        return curve
    shaft_curve = validated_curve(shaft_curve)
    shaft_braking_curve = validated_curve(shaft_braking_curve)
    if transmission is not None and ((motor_ratios is None and running_point is None) or len(transmission) != 3 or
                                     any(not math.isfinite(v) or not 0 < v <= 1 for v in transmission)):
        raise ValueError("Transmission requires motor ratios and driving, backdriving and holding factors in (0,1]")
    if motor_rating_nm is not None and (motor_ratios is None or not math.isfinite(motor_rating_nm) or motor_rating_nm <= 0):
        raise ValueError("Motor rating check needs candidate ratios and a positive finite shaft torque rating")
    if motor_speed_check_rad_s is not None:
        speed = np.asarray(motor_speed_check_rad_s, dtype=float)
        if motor_ratios is None or speed.shape != (2,) or not np.isfinite(speed).all() or speed[0] < 0 or speed[1] <= 0:
            raise ValueError("Motor speed check needs ratios, finite nonnegative joint speed and positive motor speed cap")
        motor_speed_check_rad_s = tuple(speed.tolist())
    axis = names.index(joint)
    material = get_material(arm.material_id)
    density = material.density_kg_m3

    def evaluate(design, q, acceleration_rows=None, pose_name="primary"):
        tool_frame = forward_kinematics(design,q).tool
        center = transform_point(tool_frame, local_com)
        jac = position_jacobian(design, q, point_world=center)
        arm_column = mass_matrix(design, q, density)[:, axis]
        unit_column = jac.T @ jac[:, axis]
        arm_gravity = joint_torques(design, q, density)
        unit_gravity = -jac.T @ gravity_vector()
        if tool_mass_kg:
            tool_center = transform_point(tool_frame, tool_com)
            tool_jac = position_jacobian(design, q, point_world=tool_center)
            arm_column = arm_column + tool_mass_kg * (tool_jac.T @ tool_jac[:, axis])
            arm_gravity = arm_gravity - tool_mass_kg * (tool_jac.T @ gravity_vector())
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
        if motor_ratios is not None:
            result["accelerating_motor"] = _startup_motor_ratios(gravity[axis], column[axis], span,
                                                                 motor_ratios, rotor_inertia_kg_m2, rating_reserve,
                                                                 motor_rating_nm, motor_speed_check_rad_s, transmission)
        if running_point is not None or output_speed_rad_s is not None or speed_range_rad_s is not None:
            unit_velocity = np.zeros_like(q)
            unit_velocity[axis] = 1.
            angular_axis = geometric_jacobian(design, q)[3:, axis]
            # With a single rotating joint the point follows a circle about its axis.
            unit_acceleration = np.cross(angular_axis, jac[:, axis])
            arm_velocity = coriolis_matrix(design, q, unit_velocity, density) @ unit_velocity
            if tool_mass_kg:
                arm_velocity += tool_mass_kg * (tool_jac.T @ np.cross(angular_axis, tool_jac[:, axis]))
            payload_velocity = jac.T @ unit_acceleration
            # Centripetal reaction produces no moment about the sole rotating axis.
            arm_velocity[axis] = payload_velocity[axis] = 0.
            unit_load = arm_velocity + payload_kg * payload_velocity
        if speed_range_rad_s is not None or output_speed_rad_s is not None:
            arm_terms = (arm_gravity, arm_velocity, arm_column)
            payload_terms = (unit_gravity, payload_velocity, unit_column)
            # Use the same affine-in-mass components in forward and inverse checks.
            motion_g, motion_v, motion_c = [
                [Fraction(b) + Fraction(payload_kg)*Fraction(p) for b,p in zip(base, per_kg, strict=True)]
                for base, per_kg in zip(arm_terms, payload_terms, strict=True)]

        if acceleration_rows is not None:
            for name, bias, velocity, slope, rating in zip(names, motion_g, motion_v, motion_c, ratings, strict=True):
                acceleration_rows.append((pose_name, name, bias, velocity, slope, Fraction(rating)*(1-Fraction(rating_reserve))))

        if speed_range_rad_s is not None:
            result["output_motion_rectangle"] = _output_motion_rectangle(
                names, motion_g, motion_v, motion_c, speed_span, span, ratings, rating_reserve)
            if ratings is not None:
                result["output_motion_rectangle"]["payload_interval"] = _rectangle_payload_interval(
                    names, arm_terms, payload_terms, speed_span, span, ratings, rating_reserve)
        if output_speed_rad_s is not None:
            # Keep the affine coefficients exact through limit and endpoint comparisons.
            speed_square = Fraction(output_speed_rad_s)**2
            biases = [g + v*speed_square for g, v in zip(motion_g, motion_v, strict=True)]
            rows = {}
            for i, name in enumerate(names):
                accel_load = motion_c[i] * Fraction(acceleration_rad_s2)
                demand = biases[i] + accel_load
                row = dict(gravity_nm=float(motion_g[i]), velocity_nm=float(motion_v[i]*speed_square),
                           acceleration_nm=float(accel_load), required_output_nm=float(demand))
                if ratings is not None:
                    minimum = minimum_holding_rating(abs(demand), rating_reserve)
                    row.update(minimum_output_rating_nm=minimum, output_rating_headroom_nm=float(ratings[i])-minimum,
                               passes=bool(ratings[i] >= minimum))
                rows[name] = row
            motion = dict(speed_rad_s=output_speed_rad_s, acceleration_rad_s2=acceleration_rad_s2, joints=rows)
            if ratings is not None:
                caps = [Fraction(rating)*(1-Fraction(rating_reserve)) for rating in ratings]
                motion.update(reserve_fraction=rating_reserve, all_output_ratings_pass=all(r["passes"] for r in rows.values()),
                              acceleration_interval=_rated_interval(names, biases, motion_c, caps, "rad_s2"))
            result["output_motion"] = motion
        if running_point is not None:
            speed, available = running_point
            velocity_load = unit_load * speed**2
            output = gravity + velocity_load
            driving, backdriving, _ = transmission or (1., 1., 1.)
            motoring = output[axis] * speed >= 0
            shaft = output[axis] / ratio * (1 / driving if motoring else backdriving)
            shaft_speed = speed * ratio
            if not np.isfinite(output).all() or not math.isfinite(shaft) or not math.isfinite(shaft_speed):
                raise ValueError("Nonfinite running-point demand")
            required = minimum_holding_rating(abs(shaft), rating_reserve)
            result["running_point"] = dict(joint_speed_rad_s=speed, motor_speed_rad_s=shaft_speed, ratio=ratio,
                joints={name: dict(gravity_nm=float(g), velocity_load_nm=float(v), required_output_nm=float(t))
                        for name, g, v, t in zip(names, gravity, velocity_load, output, strict=True)},
                transfer_mode="zero_output" if output[axis] == 0 else ("motoring" if motoring else "backdriving"),
                motor_torque_nm=float(shaft), minimum_rating_nm=required, reserve_fraction=rating_reserve,
                available_at_speed_nm=available, headroom_nm=available-required, passes=available >= required)
            if ratings is not None:
                running = result["running_point"]
                running["output_speed_interval"] = _running_speed_interval(
                    names, gravity, unit_load, ratings, rating_reserve)
                failed = []
                for name, rating, bias, slope in zip(names, ratings, gravity, unit_load, strict=True):
                    row = running["joints"][name]
                    signed_load = Fraction(bias) + Fraction(slope) * Fraction(speed)**2
                    minimum = minimum_holding_rating(abs(signed_load), rating_reserve)
                    passes = bool(rating >= minimum)
                    row.update(output_limit_nm=float(rating), minimum_output_rating_nm=minimum,
                               output_rating_headroom_nm=float(rating)-minimum, output_rating_passes=passes)
                    if not passes:
                        failed.append(name)
                running.update(failed_output_joints=failed, all_output_ratings_pass=not failed,
                               shaft_and_output_ratings_pass=running["passes"] and not failed)
        if ratio is not None:
            result["motor_reflected_load_inertia_kg_m2"] = reflected_inertia_kg_m2(float(column[axis]),ratio)
        return result

    travel_check = _joint_travel_check(arm.actuated_joints()[axis],axis,poses,travel_rad) if travel_rad is not None else None

    def evaluate_design(design):
        acceleration_rows = [] if poses is not None else None
        result = evaluate(design, q, acceleration_rows)
        if size_floor_travel:
            result["floor_limited_travel"] = _floor_limited_prefix(
                design,axis,poses,travel_rad,stroke_envelope_links,attachment_corners if attachment_boxes else {},
                tip_floor_height_m,floor_clearance_m)
        if stroke_envelope_links is not None:
            result["link_envelope_height_check"] = _stroke_envelope_height(design,axis,poses,travel_check,stroke_envelope_links,tip_floor_height_m)
        if poses is not None:
            rectangles = {"primary":result["output_motion_rectangle"]}
            for name, angles in poses.items():
                if name != "primary":
                    rectangles[name] = evaluate(design, np.asarray(angles), acceleration_rows, name)["output_motion_rectangle"]
            startup = _common_acceleration(acceleration_rows, (0.,0.), span, rating_reserve, include_speed=False)
            result["common_startup_acceleration_interval"] = dict(startup, speed_rad_s=0.)
            moving = _common_acceleration(acceleration_rows, speed_span, span, rating_reserve, include_speed=True)
            result["common_motion_acceleration_interval"] = dict(moving, speed_range_rad_s=speed_span.tolist())
            result["common_motion_speed_interval"] = _common_speed(acceleration_rows, span, speed_span, rating_reserve)
            if motor_ratios is not None:
                result["common_motion_motor_sizing"] = _common_motor_peaks(
                    acceleration_rows,joint,speed_span,span,motor_ratios,rotor_inertia_kg_m2,rating_reserve,transmission,shaft_curve,shaft_braking_curve,braking_power_limit_w,travel_rad)
            intervals = {pose:rectangle["payload_interval"] for pose,rectangle in rectangles.items()}
            result["common_pose_payload_interval"] = _common_pose_capacity(intervals, payload_kg)
            result["common_pose_output_rating_sizing"] = _common_output_ratings(rectangles, names, ratings)
            if braking_power_limit_w is not None:
                motor = result["common_motion_motor_sizing"]
                motor["ratios_within_braking_power_and_joint_limits"] = [
                    r["ratio"] for r in motor["candidates"] if r["shaft_braking_power"]["passes"]
                    and not result["common_pose_output_rating_sizing"]["joints_requiring_upgrade"]]
            if shaft_curve is not None:
                motor = result["common_motion_motor_sizing"]
                motor["combined_selection"] = _rank_drive_combinations(motor,result["common_pose_output_rating_sizing"])
        if gravity_structure or any(v is not None for v in (forearm_stress_limit_pa, tool_bending_limit_m, tcp_bending_limit, probe_length_limit)):
            sampled = poses if poses is not None else {"primary":q.tolist()}
            structure = beam_response(
                design, sampled, material, payload_kg, tool_mass_kg, tool_com, payload_com_m=local_com)
            checks = {}
            if forearm_stress_limit_pa is not None:
                checks["forearm_root_normal_stress"] = forearm_stress_check(structure, forearm_stress_limit_pa)
            if tool_bending_limit_m is not None:
                bending = structure["tool_bending"]
                displacement = bending["peak_m"]
                checks["tool_origin_bending"] = dict(peak_m=displacement, limit_m=tool_bending_limit_m,
                    headroom_m=tool_bending_limit_m-displacement, pose=bending["peak_pose"],
                    passes=displacement <= tool_bending_limit_m)
            if tcp_bending_limit is not None:
                checks["tcp_bending"] = _tcp_bending_check(structure["tool_bending"]["poses"], tcp[:3], float(tcp[3]))
            if probe_length_limit is not None:
                structure["probe_length_interval"] = dict(axis_tool=unit_axis.tolist(), limit_m=float(probe[3]),
                    **_probe_length_interval(structure["tool_bending"]["poses"], unit_axis, float(probe[3])))
            if checks:
                structure.update(limit_checks=checks, supplied_gravity_limits_pass=all(c["passes"] for c in checks.values()))
            result["static_gravity_structure"] = structure
        return result

    baseline = evaluate_design(arm)
    report = dict(pose_rad=q.tolist(), accelerating_joint=joint, acceleration_rad_s2=acceleration_rad_s2,
                  payload_kg=payload_kg, payload_com_m=local_com.tolist(), tool_mass_kg=tool_mass_kg, tool_com_m=tool_com.tolist(), reduction_magnitude=ratio, baseline=baseline)
    if travel_rad is not None:
        report["joint_travel_check"] = travel_check
        report["tool_tip_height_check"] = _stroke_tip_height(arm,axis,poses,report["joint_travel_check"],tip_floor_height_m)
    if mount_lift_reach_m is not None:
        report["mount_lift_endpoint_reach"] = _mount_lift_reach(arm,axis,poses,travel_check,mount_lift_reach_m)
    floor_ik = None
    if floor_aware_endpoint_ik:
        from .endpoint_floor_ik import floor_aware_endpoints
        def floor_ik(design,reach):
            links = _link_corners(design,stroke_envelope_links or ())
            def solve(corners):
                return floor_aware_endpoints(design,arm,reach,links,corners,tip_floor_height_m+floor_clearance_m,
                                             endpoint_orientation_tolerance_rad)
            results = dict(floor_aware_ik=solve(attachment_corners if attachment_boxes else {}))
            if layout_boxes:
                study = {}
                for name,(corners,dimensions) in layout_boxes.items():
                    ik = solve(corners)
                    gate = ik.get("orientation_gate",{})
                    accepted = gate.get("accepted_poses",[k for k,row in ik["poses"].items() if row["status"]=="recovered"])
                    excluded = set(reach["outside_reach_bound_poses"] + reach["invalid_stroke_poses"] +
                                   gate.get("geometrically_excluded_by_attachment",[]))
                    unknown = [k for k in ik["poses"] if k not in accepted and k not in excluded]
                    status = "excluded" if excluded else "unknown" if unknown else "feasible"
                    study[name] = dict(boxes=dimensions,status=status,accepted_poses=accepted,
                                       excluded_poses=[k for k in ik["poses"] if k in excluded],
                                       unknown_poses=unknown,endpoint_ik=ik)
                    if attachment_layout_loads is not None and name in attachment_layout_loads:
                        holding = _layout_holding(design,ik,attachment_layout_loads[name],density,ratings,rating_reserve)
                        study[name]["static_holding"] = holding
                        study[name]["geometry_and_holding_verified"] = status=="feasible" and holding["all_starts_holding_verified"]
                        if layout_startup_torque:
                            study[name]["startup_torque"] = _layout_startup(design,ik,holding,density,ratings,rating_reserve,axis,span,additional_accelerations,size_layout_acceleration,size_layout_acceleration_scale,layout_startup_forearm_stress_limit_pa,layout_startup_tcp_bending_limit)
                        if gravity_structure or any(v is not None for v in (forearm_stress_limit_pa,tool_bending_limit_m,tcp_bending_limit)):
                            structure = _layout_structure(design,ik,attachment_layout_loads[name],material,forearm_stress_limit_pa,
                                                          tool_bending_limit_m,tcp if tcp_bending_limit is not None else None)
                            study[name]["static_structure"] = structure
                            if structure["all_starts_structurally_verified"] is not None:
                                study[name]["geometry_holding_and_structure_verified"] = (
                                    study[name]["geometry_and_holding_verified"] and structure["all_starts_structurally_verified"])
                        if wall_cases:
                            study[name]["static_wall_study"] = _layout_wall_study(
                                design,ik,attachment_layout_loads[name],material,ratings,rating_reserve,forearm_stress_limit_pa,
                                tool_bending_limit_m,tcp if tcp_bending_limit is not None else None,wall_cases,status,
                                (axis,span,additional_accelerations,size_layout_acceleration,size_layout_acceleration_scale,layout_startup_forearm_stress_limit_pa,layout_startup_tcp_bending_limit) if layout_startup_torque else None)
                results["attachment_layout_study"] = study
            return results
        reach = report["mount_lift_endpoint_reach"]
        floor_arm = build_arm(sections | (section_overrides or {}))
        reach.update(floor_ik(floor_arm,reach))
    if forearm_length_changes_m is not None:
        report["mount_lift_forearm_length_study"] = _forearm_length_candidates(
            floor_arm if floor_ik else arm,axis,poses,travel_check,mount_lift_reach_m,report["mount_lift_endpoint_reach"],forearm_length_changes_m,floor_ik)
    if attachment_boxes is not None:
        heights = _sweep_boxes(arm,axis,poses,travel_check,attachment_corners,set(attachment_corners),
                               tip_floor_height_m,attached=True)
        report["attachment_height_check"] = dict(boxes=attachment_dimensions,**heights)
    if poses is not None:
        report["sampled_poses_rad"] = poses
        if interior_samples:
            names_in_order = list(waypoints)
            samples = {}
            for index, name in enumerate(poses):
                segment, step = divmod(index, interior_samples + 1)
                if step:
                    samples[name] = dict(start_pose=names_in_order[segment], end_pose=names_in_order[segment+1],
                                         fraction=step/(interior_samples + 1))
            report["interior_sample_locations"] = samples
    if ratings is not None:
        report["output_limits_nm"] = dict(zip(names, ratings.tolist()))
    if section_overrides is not None:
        report["sections"] = _section_changes(sections, section_overrides)
        candidate = evaluate_design(build_arm(sections | section_overrides))
        report["candidate"] = candidate
        report["delta_required_output_nm"] = {name:candidate["joints"][name]["required_output_nm"]
                                             - baseline["joints"][name]["required_output_nm"] for name in names}
    if gauge_sections:
        stock = sections | (section_overrides or {})
        options = []
        cache = {}
        def assess_wall(wall):
            if wall in cache:
                return cache[wall]
            section = Section(template.outer_height_m, template.outer_width_m, wall)
            _section_changes(sections, {"forearm":section})
            dimensions = stock | {"forearm":section}
            design = build_arm(dimensions)
            if dimensions == sections:
                evaluation = baseline
            elif dimensions == stock and section_overrides:
                evaluation = report["candidate"]
            else:
                evaluation = evaluate_design(design)
            sizing = evaluation.get("common_pose_output_rating_sizing")
            if sizing is None:
                sizing = _common_output_ratings({"primary":evaluation["output_motion_rectangle"]}, names, ratings)
            output_failures = {j:sizing["joints"][j] for j in sizing["joints_requiring_upgrade"]}
            gravity_checks = evaluation["static_gravity_structure"]["limit_checks"]
            eligible = not output_failures and all(check["passes"] for check in gravity_checks.values())
            cache[wall] = dict(wall_m=wall, forearm_mass_kg=design.link("forearm").mass_kg(density),
                               eligible=eligible, output_failures=output_failures, gravity_checks=gravity_checks)
            if probe_length_limit is not None:
                cache[wall]["probe_length_interval"] = evaluation["static_gravity_structure"]["probe_length_interval"]
            return cache[wall]

        for wall in gauge_sections:
            option = _assess_wall_endpoints(assess_wall, wall, deviations)
            if probe_length_limit is not None:
                option["common_probe_length_interval"] = _common_probe_length(option)
            options.append(option)
        selected = min((row for row in options if row["eligible"]), key=lambda row:row["forearm_mass_kg"], default=None)
        report["forearm_gauge_selection"] = dict(selected=selected, options=options)
        if export_selected_directory is not None:
            from .wall_export import export_selected
            if selected is None:
                raise ValueError("No eligible forearm gauge for export")
            chosen_sections = stock | {"forearm":gauge_sections[selected["wall_m"]]}
            chosen = build_arm(chosen_sections)
            if chosen.link("forearm").mass_kg(density) != selected["forearm_mass_kg"]:
                raise ValueError("Selected forearm mass differs from export geometry")
            evidence = dict(gauge=selected, payload_kg=payload_kg, payload_com_m=local_com.tolist(), tool_mass_kg=tool_mass_kg, tool_com_m=tool_com.tolist(),
                            moving_joint=joint, poses_rad=poses or {"primary":q.tolist()},
                            speed_range_rad_s=speed_span.tolist(), acceleration_range_rad_s2=span.tolist(),
                            output_limits_nm=report["output_limits_nm"], rating_reserve=rating_reserve)
            record = dict(passes=True, upper_wall_m=chosen_sections["upper_arm"].wall_thickness_m,
                          forearm_wall_m=selected["wall_m"], arm_link_mass_kg=chosen.total_mass_kg(density),
                          motion_gauge_qualification=evidence)
            export_selected(record, export_selected_directory, nominal_sections=chosen_sections)
            report["forearm_gauge_selection"]["export_directory"] = str(export_selected_directory)
    return report


def _pin_station_qualification(stations,span_tolerances,interference,reserves=None,strategies=None):
    checks = {}
    for attachment in stations:
        cone = interference.get("grasp_axis_cone_sizing",{}).get(attachment,{})
        station = cone.get("pin_stations",{})
        with_reserve = attachment in (reserves or {})
        if with_reserve:
            station = station.get("clearance_reserve",{})
        manufactured = attachment in span_tolerances
        evidence = station.get("manufacturing_span",{}) if manufactured else station
        checks[attachment] = dict(basis="manufacturing_span" if manufactured else "fixed_span",
                                  status=evidence.get("status","unassessed"),passes=evidence.get("passes"),
                                  angle_upper_rad=evidence.get("worst_case_half_angle_upper_rad"),
                                  clearance_headroom_m=evidence.get("clearance_headroom_m"),
                                  allowable_half_angle_rad=station.get("allowable_half_angle_rad") if with_reserve else cone.get("maximum_half_angle_rad"))
        strategy = (strategies or {}).get(attachment)
        if strategy:
            options = evidence.get("drawing_radii",{})
            drawing = options if strategy=="both" else options.get("one_sided",{}).get(strategy[0],{})
            pair = (drawing.get("radius_a_m"),drawing.get("radius_b_m"))
            usable = (drawing.get("usable") is True and drawing.get("clearance_passes") is True and
                      all(isinstance(r,(float,int)) and math.isfinite(r) and r>=0 for r in pair))
            checks[attachment].update(strategy=strategy,input_station_passes=evidence.get("passes"),
                input_radii_m=list(stations[attachment][1:]),applied_radii_m=list(pair) if usable else None,
                passes=usable,status=drawing.get("status","unassessed") if usable or drawing.get("usable") is False else "unassessed",
                angle_upper_rad=drawing.get("worst_case_half_angle_upper_rad"),clearance_headroom_m=drawing.get("clearance_headroom_m"))
        if with_reserve:
            checks[attachment]["required_clearance_reserve_m"] = reserves[attachment]
    return dict(passes=all(check["passes"] is True for check in checks.values()),attachments=checks)


def _apply_stock_envelope(group,height_limit,width_limit,oversize=None,reserve=None):
    group["stock_envelope_m"] = dict(max_outer_height_m=height_limit,max_outer_width_m=width_limit)
    adjusted = oversize is not None or reserve is not None
    oversize = oversize or (0.,0.)
    reserve = reserve or (0.,0.)
    if adjusted:
        group["stock_fit_allowances_m"] = {
            axis:dict(oversize_m=tol,clearance_reserve_m=gap)
            for axis,tol,gap in zip(("height","width"),oversize,reserve)}
    for candidate in group["candidates"]:
        margins = {}
        failures = []
        for index,(axis,limit) in enumerate((("height",height_limit),("width",width_limit))):
            actual = candidate[f"outer_{axis}_m"]
            margins[f"outer_{axis}_headroom_m"] = limit-actual
            if adjusted:
                # The limits and allowances specify decimal drawing dimensions.
                dim,tol,gap,available = (Fraction(str(x)) for x in (actual,oversize[index],reserve[index],limit))
                worst = dim+tol
                headroom = available-worst-gap
                margins[f"worst_outer_{axis}_m"] = float(worst)
                margins[f"worst_{axis}_fit_headroom_m"] = float(headroom)
                if headroom<0:
                    failures.append(dict(check=f"stock_outer_{axis}",nominal_m=actual,actual_m=float(worst),
                                         limit_m=limit,clearance_reserve_m=reserve[index],headroom_m=float(headroom)))
            elif actual>limit:
                failures.append(dict(check=f"stock_outer_{axis}",actual_m=actual,limit_m=limit,headroom_m=limit-actual))
        candidate["stock_envelope"] = dict(passes=not failures,**margins)
        if failures:
            candidate["passes"] = False
            candidate["rejection_reasons"] = [*candidate["rejection_reasons"],*failures]


def _compare_pareto_stock(group):
    objectives = ("nominal_forearm_mass_kg","startup_forearm_root_stress_pa","startup_tcp_bending_m")
    valid = []
    for stock in group["candidates"]:
        if stock["passes"] is not True:
            stock["pareto"] = dict(status="rejected" if stock["passes"] is False else "unassessed")
            continue
        stress = stock.get("governing_startup_forearm_root_stress") or {}
        bending = stock.get("governing_startup_tcp_bending") or {}
        values = (stock.get("nominal_forearm_mass_kg"),stress.get("peak_pa"),bending.get("peak_m"))
        invalid = [name for name,value in zip(objectives,values) if isinstance(value,bool)
                   or not isinstance(value,(float,int)) or not math.isfinite(value) or value<0]
        if invalid:
            stock["pareto"] = dict(status="unassessed_metrics",invalid_or_missing=invalid)
            continue
        valid.append((values,stock))

    frontier = []
    for values,stock in sorted(valid,key=lambda entry:entry[0]):
        # In lexicographic objective order, any strict dominator is earlier.
        witness = next((other for costs,other in frontier if costs!=values
                        and all(a<=b for a,b in zip(costs,values))),None)
        if witness is None:
            stock["pareto"] = dict(status="nondominated")
            frontier.append((values,stock))
        else:
            stock["pareto"] = dict(status="dominated",dominated_by={key:witness[key]
                                   for key in ("outer_height_m","outer_width_m","nominal_wall_m")})
    group["pareto_comparison"] = dict(minimized=list(objectives),compared=len(valid),nondominated=len(frontier))


def _profile_reaches(pose,joint,acceleration,options):
    report = startup_torque(pose,joint,acceleration,**options)
    reaches = {0.:report["mount_lift_endpoint_reach"]}
    for candidate in report.get("mount_lift_forearm_length_study",{}).get("candidates",[]):
        reaches[candidate["length_change_m"]] = candidate["endpoint_reach"]
    return reaches


def _undersize_reaches(pose,joint,acceleration,options,height,width,walls,losses,nominal):
    h,w = (float(Fraction(str(dim))-Fraction(str(loss))) for dim,loss in zip((height,width),losses))
    valid = {}
    invalid = {}
    for t,(_,lo,hi) in walls.items():
        try:
            for actual in (t,t+lo,t+hi):
                _section_changes(starting_sections(),{"forearm":Section(h,w,actual)})
        except ValueError as exc:
            invalid[t] = str(exc)
        else:
            valid[t] = walls[t]
    if not any(losses):
        reaches = nominal
    elif valid:
        sections = dict(options["section_overrides"],forearm=Section(h,w,min(valid)))
        reaches = _profile_reaches(pose,joint,acceleration,dict(options,section_overrides=sections,
                                   layout_forearm_wall_cases_m=list(valid.values())))
    else:
        reaches = {}
    checked = {}
    for delta,reach in reaches.items():
        for name in options["attachment_layout_loads"]:
            layout = reach["attachment_layout_study"][name]
            study = layout["static_wall_study"]["startup_stock_selection"]
            for row in study["candidates"]:
                checked[delta,name,row["nominal_wall_m"]] = dict(row,missing_requirements=study["missing_requirements"])
    return h,w,checked,invalid


def _dimension_margins(cases):
    result = {}
    for metric,field,unit in (("stress","governing_startup_forearm_root_stress","headroom_pa"),
                              ("bending","governing_startup_tcp_bending","headroom_m"),
                              ("joint","least_startup_joint_headroom","headroom_nm")):
        assessed = [(label,case) for label,case in cases.items() if (case.get(field) or {}).get(unit) is not None]
        item = dict(unassessed_cases=[label for label,case in cases.items() if (case.get(field) or {}).get(unit) is None])
        if assessed:
            label,case = min(assessed,key=lambda pair:(_joint_spare_nm(pair[1][field]) if metric=="joint" else pair[1][field][unit]))
            item.update(case=label,outer_height_m=case["outer_height_m"],outer_width_m=case["outer_width_m"],**case[field])
        result[metric] = item
    return result


def _select_profile_stock(group,pareto,strategies):
    if pareto:
        _compare_pareto_stock(group)
    selected = next((row for row in group["candidates"] if row["passes"]),None)
    group["selected"] = ({key:selected[key] for key in ("outer_height_m","outer_width_m","nominal_wall_m",
                          "nominal_forearm_mass_kg")} if selected else None)
    if selected and strategies:
        decisions = selected["geometry"]["pin_station_qualification"]["attachments"]
        group["selected"]["applied_pin_drawings"] = {name:dict(strategy=strategy,radii_m=decisions[name]["applied_radii_m"])
                                                    for name,strategy in strategies.items()}
    group["status"] = "incomplete_requirements" if group["missing_requirements"] else ("selected" if selected else "no_match")


def _payload_case(row,load):
    margins = row.get("governing_dimension_cases")
    if margins is None:
        cases = {"nominal":row}
        if "undersize_case" in row:
            cases["both"] = row["undersize_case"]
        margins = _dimension_margins(cases)
    return dict(payload_kg=load["payload_kg"],payload_com_m=list(load["payload_com_m"]),
                passes=row["passes"],rejection_reasons=list(row["rejection_reasons"]),
                governing_dimension_cases=margins)


def _combined_startup_ratings(load_cases,joints,extra_nm):
    """Size each output independently across assessed stock and payload cases."""
    unassessed = []
    witnesses = {}
    for payload_label,load,stock in load_cases:
        corners = stock.get("undersize_corners",{})
        if not corners and "undersize_case" in stock:
            corners = {"both":stock["undersize_case"]}
        for dimension,case in {"nominal":stock,**corners}.items():
            records = case.get("startup_rating_witnesses_by_joint",{})
            if not all(j in records for j in joints):
                unassessed.append(dict(payload_case=payload_label,dimension_case=dimension))
                continue
            for joint,record in records.items():
                if joint not in witnesses or record["required_rating_nm"]>witnesses[joint]["required_rating_nm"]:
                    witnesses[joint] = dict(record,payload_case=payload_label,payload_kg=load["payload_kg"],
                        dimension_case=dimension,outer_height_m=case["outer_height_m"],outer_width_m=case["outer_width_m"])
    rows = {}
    if not unassessed:
        for joint in joints:
            witness = witnesses[joint]
            required = minimum_holding_rating(Fraction(witness["required_rating_nm"])+Fraction(extra_nm),0.)
            installed = witness["rating_nm"]
            rows[joint] = dict(required_installed_rating_nm=required,installed_rating_nm=installed,
                               signed_spare_nm=installed-required,upgrade_nm=max(0.,required-installed),witness=witness)
    return dict(status="unassessed" if unassessed else "assessed",extra_headroom_nm=extra_nm,
                unassessed_cases=unassessed,axes=list(joints),joints=rows)


def compare_startup_profiles(pose_rad,joint,acceleration_rad_s2,*,layout_profiles_m,layout_extra_payload_kg=None,**options):
    """Compare explicit forearm stock over the requested layout payload mass cases."""
    if layout_extra_payload_kg is not None and (isinstance(layout_extra_payload_kg,bool) or
            not isinstance(layout_extra_payload_kg,(int,float)) or not math.isfinite(layout_extra_payload_kg) or layout_extra_payload_kg<0):
        raise ValueError("Extra layout payload must be a finite nonnegative mass in kg")
    args = (pose_rad,joint,acceleration_rad_s2)
    nominal = _compare_single_payload_profiles(*args,layout_profiles_m=layout_profiles_m,**options)
    if layout_extra_payload_kg is None:
        return nominal
    loads = options["attachment_layout_loads"]
    high_loads = {name:dict(load,payload_kg=load["payload_kg"]+layout_extra_payload_kg) for name,load in loads.items()}
    high = (_compare_single_payload_profiles(*args,layout_profiles_m=layout_profiles_m,
            **(options|{"attachment_layout_loads":high_loads})) if layout_extra_payload_kg else nominal)
    def stock_key(row):
        return row["outer_height_m"],row["outer_width_m"],row["nominal_wall_m"]
    joints = [j.name for j in build_arm().actuated_joints()]
    high_groups = {(g["layout"],g["length_change_m"]):g for g in high["comparisons"]}
    for group in nominal["comparisons"]:
        name = group["layout"]
        group["extra_payload_kg"] = layout_extra_payload_kg
        high_group = high_groups[name,group["length_change_m"]]
        high_stocks = {stock_key(row):row for row in high_group["candidates"]}
        for row in group["candidates"]:
            high_row = high_stocks[stock_key(row)]
            high_case = _payload_case(high_row,high_loads[name])
            row["required_startup_ratings_by_joint"] = _combined_startup_ratings(
                [("nominal",loads[name],row),("high",high_loads[name],high_row)],joints,options.get("layout_stock_joint_headroom_nm") or 0.)
            row["payload_cases"] = {"nominal":_payload_case(row,loads[name]),"high":high_case}
            if high_case["passes"] is not True:
                if row["passes"] is not False:
                    row["passes"] = high_case["passes"]
                row["rejection_reasons"] = [*row["rejection_reasons"],dict(check="high_layout_payload",
                    payload_kg=high_case["payload_kg"],status="failed" if high_case["passes"] is False else "unassessed",
                    reasons=high_case["rejection_reasons"])]
        _select_profile_stock(group,options.get("layout_stock_pareto"),dict(options.get("apply_layout_grasp_pin_drawings") or ()))
    return nominal


def _compare_single_payload_profiles(pose_rad,joint,acceleration_rad_s2,*,layout_profiles_m,layout_clearance_segments=None,
                             require_continuous_layout_clearance=False,layout_tracking_error_rad=None,size_layout_tracking_error_scale=False,scale_layout_tracking_joints=None,check_layout_tracking_travel=False,layout_interference_pairs=None,require_continuous_layout_separation=False,require_tracking_layout_separation=False,minimum_layout_separation_m=None,layout_attachment_interference_pairs=None,layout_grasp_uncertainties=None,layout_grasp_pivots_m=None,layout_grasp_axes=None,size_layout_grasp_rotation=False,size_layout_grasp_translation=False,size_layout_grasp_scale=False,size_layout_grasp_axis_cone=False,layout_grasp_pin_stations_m=None,layout_grasp_pin_span_tolerances_m=None,require_layout_grasp_pin_stations=False,layout_grasp_pin_clearance_reserves_m=None,layout_grasp_pin_radius_increments_m=None,apply_layout_grasp_pin_drawings=None,layout_stock_pareto=False,layout_stock_envelope_m=None,layout_stock_oversize_m=None,layout_stock_clearance_reserve_m=None,layout_stock_undersize_m=None,layout_stock_undersize_corners=False,layout_stock_joint_headroom_nm=None,**kwargs):
    """Compare outside profiles at independently recovered endpoints for each layout and length."""
    if (not layout_profiles_m or not kwargs.get("layout_startup_torque") or not kwargs.get("attachment_layout_loads")
            or not kwargs.get("floor_aware_endpoint_ik") or kwargs.get("mount_lift_reach_m") is None):
        raise ValueError("Profile selection needs stock options, floor-aware endpoint recovery, mount lift, layout startup torque and explicit loads")
    if kwargs.get("layout_forearm_wall_cases_m") or kwargs.get("forearm_walls_m") or kwargs.get("export_selected_directory"):
        raise ValueError("Specify each wall case in its profile entry. Profile comparison produces a design report.")
    segments = []
    for start,end,n in layout_clearance_segments or ():
        if isinstance(n,str) and n.isdecimal():
            n = int(n)
        if type(n) is not int or n<1 or not all(isinstance(p,str) and p.strip() for p in (start,end)) or start==end:
            raise ValueError("Specify distinct named clearance endpoints and a positive integer interval count")
        segments.append((start,end,n))
    pairs = []
    if minimum_layout_separation_m is not None and (not math.isfinite(minimum_layout_separation_m) or
            minimum_layout_separation_m<0 or not (require_continuous_layout_separation or require_tracking_layout_separation or layout_grasp_uncertainties)):
        raise ValueError("Minimum separation needs a finite nonnegative distance and a continuous nominal or tracking separation check")
    if require_tracking_layout_separation and layout_tracking_error_rad is None:
        raise ValueError("Tracking-aware link separation requires six joint error bounds")
    if (require_continuous_layout_separation or require_tracking_layout_separation) and not (layout_interference_pairs or layout_attachment_interference_pairs):
        raise ValueError("Continuous separation requires named link or attachment-to-link pairs")
    if layout_interference_pairs is not None:
        if not segments or not layout_interference_pairs:
            raise ValueError("Link interference checks require named segments and nonadjacent link pairs")
        arm = build_arm()
        names = {link.name for link in arm.links}
        adjacent = {frozenset((j.parent,j.child)) for j in arm.ordered_joints()}
        seen = set()
        for left,right in layout_interference_pairs:
            key = frozenset((left,right))
            if len(key)!=2 or not key<=names or key in adjacent or key in seen:
                raise ValueError("Select distinct, known nonadjacent link pairs without repetitions")
            seen.add(key)
            pairs.append((left,right))
    if layout_attachment_interference_pairs is not None:
        if not segments or not layout_attachment_interference_pairs:
            raise ValueError("Attachment separation requires named segments and attachment-to-link pairs")
        names = {link.name for link in build_arm().links}
        layouts = kwargs.get("attachment_layouts") or {}
        for attachment,link in layout_attachment_interference_pairs:
            if not isinstance(attachment,str) or not attachment or link not in names:
                raise ValueError("Supply an attachment name and a known link for each attachment-to-link pair")
            pair = ("attachment:"+attachment,link)
            if pair in pairs:
                raise ValueError("Duplicate attachment-to-link pair")
            for layout in kwargs["attachment_layout_loads"]:
                if layout not in layouts or attachment not in _attachment_geometry(layouts[layout])[0]:
                    raise ValueError(f"Unknown attachment {attachment!r} in layout {layout!r}")
            pairs.append(pair)
    if (size_layout_grasp_rotation or size_layout_grasp_translation or size_layout_grasp_scale or size_layout_grasp_axis_cone or layout_grasp_pin_stations_m) and (not layout_grasp_uncertainties or minimum_layout_separation_m is None or
            minimum_layout_separation_m<=0):
        raise ValueError("Grasp tolerance sizing requires declared grasp uncertainties and a positive minimum separation")
    grasp = {}
    if layout_grasp_uncertainties is not None:
        if not layout_grasp_uncertainties:
            raise ValueError("Supply at least one attachment grasp uncertainty")
        checked = {body for pair in pairs for body in pair}
        for attachment,translation,angle in layout_grasp_uncertainties:
            translation,angle = float(translation),float(angle)
            if (not isinstance(attachment,str) or "attachment:"+attachment not in checked or attachment in grasp or
                    not math.isfinite(translation) or not math.isfinite(angle) or min(translation,angle)<0):
                raise ValueError("Grasp uncertainty requires a distinct checked attachment and two finite nonnegative bounds")
            grasp[attachment] = (translation,angle)
    pivots = {}
    for attachment,x,y,z in layout_grasp_pivots_m or ():
        pivot = tuple(map(float,(x,y,z)))
        if attachment not in grasp or attachment in pivots or not all(map(math.isfinite,pivot)):
            raise ValueError("Each grasp pivot requires a distinct attachment with grasp uncertainty and three finite tool coordinates")
        pivots[attachment] = pivot
    axes = {}
    for attachment,x,y,z in layout_grasp_axes or ():
        from .stock_interference import unit_grasp_axis
        if attachment not in grasp or attachment in axes:
            raise ValueError("Each grasp axis requires a distinct attachment with grasp uncertainty")
        axes[attachment] = unit_grasp_axis((x,y,z))
    stations = {}
    for attachment,span,radius_a,radius_b in layout_grasp_pin_stations_m or ():
        values = tuple(map(float,(span,radius_a,radius_b)))
        if (attachment not in axes or attachment in stations or not all(map(math.isfinite,values))
                or values[0]<=0 or min(values[1:])<0):
            raise ValueError("Pin stations require a distinct attachment with a declared axis, positive span and two finite nonnegative radii")
        stations[attachment] = values
    if require_layout_grasp_pin_stations and not stations:
        raise ValueError("Pin station qualification requires at least one declared station pair")
    span_tolerances = {}
    for attachment,tolerance in layout_grasp_pin_span_tolerances_m or ():
        tolerance = float(tolerance)
        if attachment not in stations or attachment in span_tolerances or not math.isfinite(tolerance) or tolerance<0.:
            raise ValueError("Pin span tolerance requires a distinct declared station pair and a finite nonnegative length")
        span_tolerances[attachment] = tolerance
    reserves = {}
    for attachment,reserve in layout_grasp_pin_clearance_reserves_m or ():
        reserve = float(reserve)
        if attachment not in stations or attachment in reserves or not math.isfinite(reserve) or reserve<0.:
            raise ValueError("Pin clearance reserve requires a distinct declared station pair and a finite nonnegative length")
        reserves[attachment] = reserve
    increments = {}
    for attachment,increment in layout_grasp_pin_radius_increments_m or ():
        increment = float(increment)
        if attachment not in stations or attachment in increments or not math.isfinite(increment) or increment<=0.:
            raise ValueError("Pin radius increment requires a distinct declared station pair and a finite positive length")
        increments[attachment] = increment
    strategies = {}
    for attachment,strategy in apply_layout_grasp_pin_drawings or ():
        if attachment not in increments or attachment in strategies or strategy not in ("a-only","b-only","both"):
            raise ValueError("Applying a pin drawing requires a distinct attachment with a drawing increment and an a-only, b-only or both strategy")
        strategies[attachment] = strategy
    if size_layout_grasp_axis_cone and not axes:
        raise ValueError("Grasp axis cone sizing requires an explicit attachment rotation axis")
    if scale_layout_tracking_joints is not None:
        names = [joint.name for joint in build_arm().actuated_joints()]
        if (not isinstance(scale_layout_tracking_joints,(tuple,list)) or not scale_layout_tracking_joints or
                any(name not in names for name in scale_layout_tracking_joints) or
                len(set(scale_layout_tracking_joints))!=len(scale_layout_tracking_joints)):
            raise ValueError("Select one or more distinct actuated joint names for tracking error sizing")
    if check_layout_tracking_travel and (not segments or layout_tracking_error_rad is None):
        raise ValueError("Tracking travel requires named segments and six error bounds")
    if (size_layout_tracking_error_scale or scale_layout_tracking_joints is not None) and not require_continuous_layout_clearance:
        raise ValueError("Tracking error floor sizing requires continuous layout clearance")
    if (size_layout_tracking_error_scale or scale_layout_tracking_joints is not None) and layout_tracking_error_rad is None:
        raise ValueError("Tracking error scale sizing needs six requested joint error bounds")
    if layout_tracking_error_rad is not None:
        errors = np.asarray(layout_tracking_error_rad,dtype=float)
        if (not (require_continuous_layout_clearance or check_layout_tracking_travel or require_tracking_layout_separation) or errors.shape!=(6,) or
                not np.isfinite(errors).all() or (errors<0).any()):
            raise ValueError("Tracking checks require a requested floor, travel or link separation check and six finite nonnegative errors")
        layout_tracking_error_rad = errors.tolist()
    if require_continuous_layout_clearance and not segments:
        raise ValueError("Continuous layout clearance requires at least one named segment")
    if sum(n+1 for _,_,n in segments)>MAX_POSES:
        raise ValueError(f"Inter-pose clearance supports at most {MAX_POSES} total samples per layout")
    if layout_stock_envelope_m is not None:
        if (not isinstance(layout_stock_envelope_m,(tuple,list)) or len(layout_stock_envelope_m)!=2
                or any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or v<=0
                       for v in layout_stock_envelope_m)):
            raise ValueError("Stock envelope requires two positive finite limits in metres: outer height and width")
    for allowance in (layout_stock_oversize_m,layout_stock_clearance_reserve_m):
        if allowance is not None and (layout_stock_envelope_m is None or not isinstance(allowance,(tuple,list)) or len(allowance)!=2
                or any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or v<0 for v in allowance)):
            raise ValueError("Stock fit allowances require an envelope and two finite nonnegative lengths in metres")
    if layout_stock_joint_headroom_nm is not None:
        if not layout_stock_undersize_corners:
            raise ValueError("Stock joint headroom requires independent undersize corners")
        if (isinstance(layout_stock_joint_headroom_nm,bool) or not isinstance(layout_stock_joint_headroom_nm,(float,int))
                or not math.isfinite(layout_stock_joint_headroom_nm) or layout_stock_joint_headroom_nm<0):
            raise ValueError("Stock joint headroom must be finite and nonnegative")
    if layout_stock_undersize_corners and layout_stock_undersize_m is None:
        raise ValueError("Independent undersize corners require outer dimension losses")
    if layout_stock_undersize_m is not None and (not isinstance(layout_stock_undersize_m,(tuple,list)) or len(layout_stock_undersize_m)!=2
            or any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or v<0 for v in layout_stock_undersize_m)):
        raise ValueError("Stock undersize requires two finite nonnegative dimension losses in metres")
    profiles = {}
    for row in layout_profiles_m:
        if len(row)!=5:
            raise ValueError("Profile entry requires outer height, width, nominal wall and two signed deviations")
        h,w,t,lo,hi = row
        walls = profiles.setdefault((h,w),{})
        if t in walls or not all(math.isfinite(v) for v in row) or lo>hi:
            raise ValueError("Supply distinct nominal sections with finite, ordered wall deviations")
        for actual in (t,t+lo,t+hi):
            _section_changes(starting_sections(),{"forearm":Section(h,w,actual)})
        walls[t] = (t,lo,hi)

    groups = {}
    links = list(dict.fromkeys([*(kwargs.get("stroke_envelope_links") or []),"forearm"]))
    for (height,width),walls in sorted(profiles.items()):
        sections = dict(kwargs.get("section_overrides") or {})
        sections["forearm"] = Section(height,width,min(walls))
        options = dict(kwargs,section_overrides=sections,stroke_envelope_links=links,
                       layout_forearm_wall_cases_m=list(walls.values()))
        reaches = _profile_reaches(pose_rad,joint,acceleration_rad_s2,options)
        if layout_stock_undersize_m is not None:
            dh,dw = layout_stock_undersize_m
            corner_losses = {"both": (dh,dw)}
            if layout_stock_undersize_corners:
                corner_losses.update(height_only=(dh,0.),width_only=(0.,dw))
            reduced_by_loss = {loss: _undersize_reaches(pose_rad,joint,acceleration_rad_s2,options,
                                   height,width,walls,loss,reaches) for loss in dict.fromkeys(corner_losses.values())}
        for delta,reach in reaches.items():
            if segments:
                from .endpoint_floor_ik import sampled_segment_floor, tracking_joint_travel
                design = _changed_forearm_length(build_arm(starting_sections()|sections),delta)
                corners = _link_corners(design,links)
            for name in kwargs["attachment_layout_loads"]:
                layout = reach["attachment_layout_study"][name]
                selection = layout["static_wall_study"]["startup_stock_selection"]
                group = groups.setdefault((delta,name),dict(length_change_m=delta,layout=name,candidates=[],
                    missing_requirements=selection["missing_requirements"]))
                poses = layout["endpoint_ik"]["poses"]
                minimum = min((dict(pose=pose,height_m=r["minimum_height_m"],headroom_m=r["floor_headroom_m"],
                                    witness=r["minimum_witness"]) for pose,r in poses.items() if r["status"]=="recovered"),
                              key=lambda v:v["headroom_m"],default=None)
                geometry = dict(status=layout["status"],accepted_poses=layout["accepted_poses"],
                                excluded_poses=layout["excluded_poses"],unknown_poses=layout["unknown_poses"],
                                minimum_recovered_clearance=minimum)
                gate_failures = []
                if segments:
                    attachments,_ = _attachment_geometry(kwargs["attachment_layouts"][name])
                    geometry["inter_pose_floor"] = sampled_segment_floor(design,layout,segments,corners,attachments,
                        reach["mount_lift_m"],layout["endpoint_ik"]["required_height_m"],continuous=require_continuous_layout_clearance,
                        tracking_errors=layout_tracking_error_rad if require_continuous_layout_clearance else None,size_tracking_scale=size_layout_tracking_error_scale,
                        scale_joints=scale_layout_tracking_joints)
                    floor = geometry["inter_pose_floor"]
                    if "tracking_status" in floor:
                        check,gate = "tracking_inter_pose_floor",floor["tracking_status"]
                    elif "continuous_status" in floor:
                        check,gate = "continuous_inter_pose_floor",floor["continuous_status"]
                    else:
                        check,gate = "sampled_inter_pose_floor",floor["status"]
                    if gate not in ("sampled_clear","bounded_clear"):
                        gate_failures.append(dict(check=check,status=gate))
                    if check_layout_tracking_travel:
                        travel = tracking_joint_travel(design,layout,segments,layout_tracking_error_rad)
                        geometry["tracking_joint_travel"] = travel
                        if travel["status"]!="bounded_clear":
                            gate_failures.append(dict(check="tracking_joint_travel",status=travel["status"]))
                    if pairs:
                        from .stock_interference import sampled_self_interference
                        interference = sampled_self_interference(design,layout,segments,pairs,continuous=require_continuous_layout_separation,
                            tracking_errors=layout_tracking_error_rad if require_tracking_layout_separation else None,
                            minimum_distance_m=minimum_layout_separation_m,attachment_boxes=layout["boxes"],grasp_uncertainties=grasp or None,grasp_pivots_m=pivots,grasp_axes=axes,
                            size_grasp_rotation=size_layout_grasp_rotation,size_grasp_translation=size_layout_grasp_translation,
                            size_grasp_scale=size_layout_grasp_scale,size_grasp_axis_cone=size_layout_grasp_axis_cone,grasp_pin_stations_m=stations,
                            grasp_pin_span_tolerances_m=span_tolerances,grasp_pin_clearance_reserves_m=reserves,grasp_pin_radius_increments_m=increments)
                        geometry["sampled_self_interference"] = interference
                        if grasp:
                            status = interference["grasp_separation"]["status"]
                            if status!="bounded_clear":
                                gate_failures.append(dict(check="grasp_self_interference",status=status))
                        elif require_tracking_layout_separation:
                            status = interference["tracking_separation"]["status"]
                            if status!="bounded_clear":
                                gate_failures.append(dict(check="tracking_self_interference",status=status))
                        elif require_continuous_layout_separation:
                            status = interference["continuous_separation"]["status"]
                            if status!="bounded_clear":
                                gate_failures.append(dict(check="continuous_self_interference",status=status))
                        elif interference["status"]!="sampled_clear":
                            gate_failures.append(dict(check="sampled_self_interference",status=interference["status"]))
                if require_layout_grasp_pin_stations or strategies:
                    qualification = _pin_station_qualification(stations,span_tolerances,geometry.get("sampled_self_interference",{}),reserves,strategies)
                    geometry["pin_station_qualification"] = qualification
                    for attachment,station in qualification["attachments"].items():
                        if station["passes"] is not True:
                            gate_failures.append(dict(check="pin_station_clearance",attachment=attachment,
                                                      basis=station["basis"],status=station["status"]))
                for candidate in selection["candidates"]:
                    t = candidate["nominal_wall_m"]
                    row = dict(candidate,outer_height_m=height,outer_width_m=width,
                               evaluated_walls_m=sorted(set((t,t+walls[t][1],t+walls[t][2]))),geometry=geometry)
                    if gate_failures:
                        if row["passes"] is not None:
                            row["passes"] = False
                        row["rejection_reasons"] = [*row["rejection_reasons"],*gate_failures]
                    if layout_stock_undersize_m is not None:
                        group["stock_undersize_m"] = list(layout_stock_undersize_m)
                        cases = {}
                        for label,loss in corner_losses.items():
                            h,w,reduced,invalid = reduced_by_loss[loss]
                            if t in invalid:
                                evidence = dict(passes=False,rejection_reasons=[dict(check="invalid_section",detail=invalid[t])])
                            else:
                                evidence = reduced[delta,name,t]
                            cases[label] = dict(evidence,outer_height_m=h,outer_width_m=w)
                            if evidence["passes"] is not True:
                                if row["passes"] is not False:
                                    row["passes"] = evidence["passes"]
                                reason = dict(check="stock_undersize",status="failed" if evidence["passes"] is False else "unassessed",
                                              reasons=evidence["rejection_reasons"])
                                if layout_stock_undersize_corners:
                                    reason["dimension_case"] = label
                                row["rejection_reasons"] = [*row["rejection_reasons"],reason]
                        row["undersize_case"] = cases["both"]
                        if layout_stock_undersize_corners:
                            group["independent_undersize_corners"] = True
                            row["undersize_corners"] = cases
                            row["governing_dimension_cases"] = _dimension_margins({"nominal":row,**cases})
                            if layout_stock_joint_headroom_nm is not None:
                                witness = row["governing_dimension_cases"]["joint"]
                                margin = witness.get("headroom_nm")
                                complete = not witness["unassessed_cases"] and margin is not None
                                remaining = _joint_spare_nm(witness)-Fraction(layout_stock_joint_headroom_nm) if complete else None
                                passes = complete and remaining>=0
                                row["joint_headroom_requirement"] = dict(required_nm=layout_stock_joint_headroom_nm,
                                    passes=passes if complete else None,
                                    remaining_nm=float(remaining) if complete else None)
                                if not passes:
                                    if row["passes"] is not False:
                                        row["passes"] = False if complete else None
                                    row["rejection_reasons"] = [*row["rejection_reasons"],dict(check="stock_joint_headroom",
                                        status="failed" if complete else "unassessed",required_nm=layout_stock_joint_headroom_nm,
                                        witness=witness)]
                    group["candidates"].append(row)
    for group in groups.values():
        ordered = sorted(group["candidates"],key=lambda r:(r["nominal_forearm_mass_kg"],r["outer_height_m"],
                                                            r["outer_width_m"],r["nominal_wall_m"]))
        group["candidates"] = ordered
        if layout_stock_envelope_m is not None:
            _apply_stock_envelope(group,*layout_stock_envelope_m,layout_stock_oversize_m,layout_stock_clearance_reserve_m)
        _select_profile_stock(group,layout_stock_pareto,strategies)
    return dict(stroke_envelope_links=links,comparisons=list(groups.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose-rad", type=float, nargs=6, required=True)
    parser.add_argument("--export-selected", help="Publish the eligible nominal forearm and arm to a new STEP/URDF bundle")
    parser.add_argument("--forearm-wall-deviation-m", type=float, nargs=3, action="append",
                        metavar=("NOMINAL","MIN_DELTA","MAX_DELTA"),
                        help="Also evaluate a catalog gauge at two signed offsets from nominal in metres; repeat per gauge")
    parser.add_argument("--minimum-layout-separation-m",type=float,help="Required minimum distance between each continuously checked link-box pair in metres")
    parser.add_argument("--require-tracking-layout-separation",action="store_true",help="Require continuous separation of the named link pairs under the full tracking error bounds")
    parser.add_argument("--require-continuous-layout-separation",action="store_true",help="Bound relative motion of the requested link boxes between segment samples")
    parser.add_argument("--require-layout-grasp-pin-stations",action="store_true",
                        help="Select stock only when every supplied pin station pair meets the clearance cone at its shortest specified spacing")
    parser.add_argument("--apply-layout-grasp-pin-drawing",nargs=2,action="append",metavar=("ATTACHMENT","STRATEGY"),
                        help="Select stock using the specified rounded station drawing: a-only, b-only or both")
    parser.add_argument("--layout-grasp-pin-radius-increment-m",nargs=2,action="append",metavar=("ATTACHMENT","STEP_M"),
                        help="Round both recommended station radii inward to the specified drawing increment and replay clearance")
    parser.add_argument("--layout-grasp-pin-clearance-reserve-m",nargs=2,action="append",metavar=("ATTACHMENT","RESERVE_M"),
                        help="Size the station spacing with additional clearance above the minimum gap")
    parser.add_argument("--layout-grasp-pin-span-tolerance-m",nargs=2,action="append",metavar=("ATTACHMENT","PLUS_MINUS_TOLERANCE_M"),
                        help="Check the shortest manufactured spacing and size its minimum nominal value")
    parser.add_argument("--layout-grasp-pin-stations-m",nargs=4,action="append",metavar=("ATTACHMENT","AXIAL_SPAN","RADIUS_A","RADIUS_B"),
                        help="Compare independent transverse locating radii at two pin stations with the terminal-link angle tolerance")
    parser.add_argument("--size-layout-grasp-axis-cone",action="store_true",help="Size the terminal-link clearance cone about each declared grasp axis for arbitrary rotation at fixed grasp translation")
    parser.add_argument("--size-layout-grasp-scale",action="store_true",help="Size a common multiplier on each grasp’s translation and rotation tolerances")
    parser.add_argument("--size-layout-grasp-translation",action="store_true",help="Size the supported rigid translation for each grasp at its fixed rotation allowance")
    parser.add_argument("--size-layout-grasp-rotation",action="store_true",help="Size the supported rotation cap for each named grasp at its fixed translation allowance")
    parser.add_argument("--layout-grasp-axis",nargs=4,action="append",metavar=("ATTACHMENT","X","Y","Z"),
                        help="Restrict grasp rotation to either sign about this tool-frame direction through the grasp pivot")
    parser.add_argument("--layout-grasp-pivot-m",nargs=4,action="append",metavar=("ATTACHMENT","X","Y","Z"),
                        help="Set the attachment rotation pivot in tool coordinates, in metres (default box center)")
    parser.add_argument("--layout-grasp-uncertainty",nargs=3,action="append",metavar=("ATTACHMENT","TRANSLATION_M","ROTATION_RAD"),
                        help="Bound rigid translation after rotation about the attachment grasp pivot for continuous pair separation")
    parser.add_argument("--layout-attachment-interference-pair",nargs=2,action="append",metavar=("ATTACHMENT","LINK"),
                        help="Check the named tool-frame attachment envelope against a link envelope")
    parser.add_argument("--layout-interference-pair",nargs=2,action="append",metavar=("LINK_A","LINK_B"),
                        help="Require sampled separation between these nonadjacent link outer boxes")
    parser.add_argument("--check-layout-tracking-travel",action="store_true",help="Check the full requested tracking error against each joint travel limit throughout the named segments")
    parser.add_argument("--scale-layout-tracking-joints",nargs="+",metavar="JOINT",help="Size errors on these joints while retaining the supplied errors on every other joint")
    parser.add_argument("--size-layout-tracking-error-scale",action="store_true",help="Size a common scale on the six tracking error limits over all requested segments")
    parser.add_argument("--layout-tracking-error-rad",type=float,nargs=6,metavar=("E1","E2","E3","E4","E5","E6"),
                        help="Maximum absolute J1 through J6 angle errors throughout each continuously checked move")
    parser.add_argument("--require-continuous-layout-clearance",action="store_true",help="Require a conservative continuous floor-height bound on each requested joint-linear segment")
    parser.add_argument("--layout-clearance-segment",nargs=3,action="append",metavar=("FROM","TO","INTERVALS"),
                        help="Screen profile candidates at explicit joint-linear samples between accepted endpoint poses")
    parser.add_argument("--layout-extra-payload-kg",type=float,help="Also qualify each layout at this additional workpiece mass and its specified workpiece center")
    parser.add_argument("--layout-stock-joint-headroom-nm",type=float,help="Minimum extra output torque rating on every axis across four stock dimension cases")
    parser.add_argument("--layout-stock-undersize-corners",action="store_true",help="Also check separate height-only and width-only losses")
    parser.add_argument("--layout-stock-undersize-m",type=float,nargs=2,metavar=("HEIGHT_LOSS","WIDTH_LOSS"),
                        help="Also qualify the section with both outer dimensions reduced by these amounts")
    parser.add_argument("--layout-stock-oversize-m",type=float,nargs=2,metavar=("HEIGHT","WIDTH"),help="Maximum positive increase in each overall stock dimension")
    parser.add_argument("--layout-stock-clearance-reserve-m",type=float,nargs=2,metavar=("HEIGHT","WIDTH"),help="Total assembly gap required on each installed dimension")
    parser.add_argument("--layout-stock-envelope-m",type=float,nargs=2,metavar=("MAX_HEIGHT","MAX_WIDTH"),
                        help="Limit nominal forearm outside height and width in the specified section orientation")
    parser.add_argument("--layout-stock-pareto",action="store_true",help="Compare passing stocks by nominal forearm mass, peak startup root stress and peak TCP bending within each group")
    parser.add_argument("--export-layout-candidates-csv",metavar="PATH",help="Write every considered stock and its governing constraint margins to a new CSV file")
    parser.add_argument("--export-layout-selection-csv",metavar="PATH",help="Write selected stock, governing checks and station drawings to a new CSV file")
    parser.add_argument("--layout-profile-m",nargs=5,type=float,action="append",metavar=("HEIGHT","WIDTH","WALL","MIN_DELTA","MAX_DELTA"),
                        help="Compare forearm outer profiles with nominal and deviated walls at independently recovered layout endpoints")
    parser.add_argument("--forearm-walls-m", nargs="+", type=float,
                        help="Select the lightest eligible forearm from explicit wall thicknesses at fixed outer dimensions")
    parser.add_argument("--forearm-stress-limit-pa", type=float, help="Maximum gravity-only forearm root normal stress magnitude, Pa")
    parser.add_argument("--tool-bending-limit-m", type=float, help="Maximum gravity-only bending displacement of tool origin, m")
    parser.add_argument("--probe-length-limit", type=float, nargs=4, metavar=("AX","AY","AZ","LIMIT_M"),
                        help="Report allowable nonnegative rigid probe lengths along a tool-local direction under gravity bending")
    parser.add_argument("--tcp-bending-limit", type=float, nargs=4, metavar=("X_M","Y_M","Z_M","LIMIT_M"),
                        help="Gravity bending limit at a rigid tool-local point under the independently specified payload")
    parser.add_argument("--gravity-structure", action="store_true",
                        help="Compute static tube stress and beam displacement at the same sampled configurations")
    parser.add_argument("--additional-poses", help="JSON file of additional named J1–J6 poses for common payload sizing")
    parser.add_argument("--interior-samples", type=int, default=0,
                        help="Number of equally spaced joint-space samples per segment between ordered named poses")
    parser.add_argument("--joint", required=True)
    parser.add_argument("--acceleration-rad-s2", required=True, type=float)
    parser.add_argument("--payload-kg", type=float, default=0.)
    parser.add_argument("--tool-mass-kg", type=float, default=0., help="Fixed tool point mass in kg")
    parser.add_argument("--tool-com-m", type=float, nargs=3, default=(0.,0.,0.), help="Fixed tool center in tool-local metres")
    parser.add_argument("--payload-com-m", type=float, nargs=3, default=(0.,0.,0.), metavar=("X","Y","Z"),
                        help="Point payload center relative to the rigid tool frame in metres")
    parser.add_argument("--ratio", type=float, help="Ideal motor-to-joint reduction magnitude on the accelerating axis")
    parser.add_argument("--limits-nm", nargs=6, type=float, help="Symmetric joint output ratings, J1 through J6")
    parser.add_argument("--size-acceleration-range", type=float, nargs=2, metavar=("MIN","MAX"),
                        help="Size symmetric joint output ratings over this signed interval in rad/s²")
    parser.add_argument("--rating-reserve", type=float, default=0., help="Fraction of rated torque to leave unused")
    parser.add_argument("--motor-ratios", nargs="+", type=float, help="Candidate ideal reduction magnitudes at the accelerating joint")
    parser.add_argument("--shaft-curve-point", type=float, nargs=2, action="append", metavar=("ABS_RAD_S","AVAILABLE_NM"),
                        help="Repeat in increasing speed order for a symmetric nonincreasing shaft torque curve")
    parser.add_argument("--shaft-braking-curve-point", type=float, nargs=2, action="append", metavar=("ABS_RAD_S","AVAILABLE_NM"),
                        help="Optional curve for negative motor shaft power; standstill uses the primary curve")
    parser.add_argument("--endpoint-orientation-tolerance-rad",type=float,help="Maximum tool-frame angle change for accepting a recovered floor-aware endpoint")
    parser.add_argument("--floor-aware-endpoint-ik",action="store_true",help="Recover endpoint position subject to the floor, preferring original frame orientation")
    parser.add_argument("--forearm-length-changes-m",type=float,nargs="+",help="Compare explicit forearm length changes in metres for raised-mount position recovery")
    parser.add_argument("--mount-lift-reach-m",type=float,help="Recover original world endpoints with position-only IK after a vertical mount lift in metres")
    parser.add_argument("--size-floor-travel",action="store_true",help="Find the largest requested signed stroke prefix clearing the floor at all starts")
    parser.add_argument("--floor-clearance-m",type=float,default=0.,help="Extra clearance above the floor for stroke prefix sizing")
    parser.add_argument("--layout-startup-tcp-bending-limit",type=float,nargs=4,metavar=("X","Y","Z","LIMIT_M"),
                        help="Limit equivalent startup bending displacement of a specified tool-local working point in metres")
    parser.add_argument("--layout-startup-forearm-stress-limit-pa",type=float,help="Maximum forearm root normal stress under gravity and zero-speed startup inertia")
    parser.add_argument("--size-layout-acceleration-scale",action="store_true",help="Find the allowable common scale on all requested layout startup accelerations")
    parser.add_argument("--size-layout-acceleration",metavar="JOINT",help="Size one signed startup acceleration range with all other requested ranges fixed")
    parser.add_argument("--layout-joint-acceleration",nargs=3,action="append",metavar=("JOINT","MIN","MAX"),
                        help="Additional simultaneously accelerating joint for layout startup output checks, rad/s²")
    parser.add_argument("--layout-startup-torque",action="store_true",help="Check signed single-axis startup output torques at recovered layout endpoints")
    parser.add_argument("--layout-forearm-wall-case-m",nargs=3,type=float,action="append",metavar=("NOMINAL","MIN_DELTA","MAX_DELTA"),
                        help="Repeat to check nominal and two specified forearm wall deviations at recovered layout endpoints")
    parser.add_argument("--attachment-layout-loads",help="JSON mapping from geometry layout name to explicit static tool and payload mass/center records")
    parser.add_argument("--attachment-layouts",help="JSON object mapping alternative layout names to complete tool-local box lists")
    parser.add_argument("--attachment-box",action="append",nargs=7,metavar=("NAME","CX","CY","CZ","SX","SY","SZ"),
                        help="Rigid tool-local box: name, center and full side lengths in metres; repeat per attachment")
    parser.add_argument("--stroke-envelope-link", action="append",help="Also check this link outer box during travel; repeat for additional links")
    parser.add_argument("--tip-floor-height-m",type=float,help="Minimum world height of the tool frame origin during each valid stroke")
    parser.add_argument("--travel-rad", type=float, help="Estimate power-limited rest-to-rest time for signed single-joint travel in radians")
    parser.add_argument("--shaft-braking-power-limit-w", type=float, help="Maximum instantaneous absorbed shaft mechanical power in watts")
    parser.add_argument("--rotor-inertia-kg-m2", type=float, help="Motor rotor inertia at its shaft")
    parser.add_argument("--startup-transmission", type=float, nargs=3, metavar=("DRIVE_EFF","BACKDRIVE_EFF","HOLD_FACTOR"),
                        help="Incipient moving efficiencies and independently specified blocked torque transfer factor")
    parser.add_argument("--motor-rating-nm", type=float, help="Available shaft torque rating for the startup case")
    parser.add_argument("--motor-speed-check-rad-s", type=float, nargs=2, metavar=("JOINT_REQUIRED","MOTOR_MAX"),
                        help="Independent joint speed requirement and motor speed cap, both magnitudes")
    parser.add_argument("--size-speed-range", type=float, nargs=2, metavar=("MIN","MAX"),
                        help="Size outputs over signed speeds and the supplied --size-acceleration-range at this pose")
    parser.add_argument("--output-speed-rad-s", type=float,
                        help="Evaluate six joint outputs at this signed speed and the supplied acceleration")
    parser.add_argument("--running-point", type=float, nargs=2, metavar=("SIGNED_JOINT_RAD_S","AVAILABLE_SHAFT_NM"),
                        help="Constant speed at the supplied pose; specify --ratio and available torque magnitude at its signed motor speed and load direction")
    parser.add_argument("--compare-section", nargs=4, action="append", metavar=("LINK","HEIGHT_M","WIDTH_M","WALL_M"))
    args = parser.parse_args()
    try:
        layouts = _load_json_mapping(args.attachment_layouts)
        layout_loads = _load_json_mapping(args.attachment_layout_loads)
        from functools import partial
        if (args.layout_stock_oversize_m is not None or args.layout_stock_clearance_reserve_m is not None) and not args.layout_stock_envelope_m:
            parser.error("Stock fit allowances require --layout-stock-envelope-m")
        if args.layout_extra_payload_kg is not None and not args.layout_profile_m:
            parser.error("--layout-extra-payload-kg requires --layout-profile-m")
        if args.layout_stock_joint_headroom_nm is not None and not args.layout_stock_undersize_corners:
            parser.error("--layout-stock-joint-headroom-nm requires --layout-stock-undersize-corners")
        if args.layout_stock_undersize_corners and args.layout_stock_undersize_m is None:
            parser.error("--layout-stock-undersize-corners requires --layout-stock-undersize-m")
        if args.layout_stock_undersize_m is not None and not args.layout_profile_m:
            parser.error("--layout-stock-undersize-m requires --layout-profile-m")
        if args.layout_stock_envelope_m is not None and not args.layout_profile_m:
            parser.error("--layout-stock-envelope-m requires --layout-profile-m")
        if args.layout_stock_pareto and not args.layout_profile_m:
            parser.error("--layout-stock-pareto requires --layout-profile-m")
        if args.export_layout_candidates_csv and not args.layout_profile_m:
            parser.error("--export-layout-candidates-csv requires --layout-profile-m")
        if args.export_layout_selection_csv and args.export_layout_candidates_csv:
            import os
            paths = (args.export_layout_selection_csv,args.export_layout_candidates_csv)
            if os.path.realpath(paths[0])==os.path.realpath(paths[1]) or any(os.path.lexists(p) for p in paths):
                parser.error("Use two distinct new output paths for the selection and candidate CSV files")
        if args.export_layout_selection_csv and not args.layout_profile_m:
            parser.error("--export-layout-selection-csv requires --layout-profile-m")
        if (args.layout_clearance_segment or args.require_continuous_layout_clearance or args.layout_tracking_error_rad or args.size_layout_tracking_error_scale or args.scale_layout_tracking_joints or args.check_layout_tracking_travel or args.layout_interference_pair or args.require_continuous_layout_separation or args.require_tracking_layout_separation or args.minimum_layout_separation_m is not None or args.layout_attachment_interference_pair or args.layout_grasp_uncertainty or args.layout_grasp_pivot_m or args.layout_grasp_axis or args.size_layout_grasp_rotation or args.size_layout_grasp_translation or args.size_layout_grasp_scale or args.size_layout_grasp_axis_cone or args.layout_grasp_pin_stations_m or args.layout_grasp_pin_span_tolerance_m or args.layout_grasp_pin_clearance_reserve_m or args.layout_grasp_pin_radius_increment_m or args.apply_layout_grasp_pin_drawing or args.require_layout_grasp_pin_stations) and not args.layout_profile_m:
            raise ValueError("Inter-pose clearance segments require a layout profile comparison")
        evaluate = partial(compare_startup_profiles,layout_profiles_m=args.layout_profile_m,
                           layout_clearance_segments=args.layout_clearance_segment,require_continuous_layout_clearance=args.require_continuous_layout_clearance,
                           layout_tracking_error_rad=args.layout_tracking_error_rad,size_layout_tracking_error_scale=args.size_layout_tracking_error_scale,
                           scale_layout_tracking_joints=args.scale_layout_tracking_joints,check_layout_tracking_travel=args.check_layout_tracking_travel,layout_interference_pairs=args.layout_interference_pair,require_continuous_layout_separation=args.require_continuous_layout_separation,
                           require_tracking_layout_separation=args.require_tracking_layout_separation,
                           minimum_layout_separation_m=args.minimum_layout_separation_m,layout_attachment_interference_pairs=args.layout_attachment_interference_pair,
                           layout_grasp_uncertainties=args.layout_grasp_uncertainty,layout_grasp_pivots_m=args.layout_grasp_pivot_m,layout_grasp_axes=args.layout_grasp_axis,size_layout_grasp_rotation=args.size_layout_grasp_rotation,
                           size_layout_grasp_translation=args.size_layout_grasp_translation,size_layout_grasp_scale=args.size_layout_grasp_scale,size_layout_grasp_axis_cone=args.size_layout_grasp_axis_cone,
                           layout_grasp_pin_stations_m=args.layout_grasp_pin_stations_m,
                           layout_grasp_pin_span_tolerances_m=args.layout_grasp_pin_span_tolerance_m,
                           require_layout_grasp_pin_stations=args.require_layout_grasp_pin_stations,
                           layout_grasp_pin_clearance_reserves_m=args.layout_grasp_pin_clearance_reserve_m,
                           layout_grasp_pin_radius_increments_m=args.layout_grasp_pin_radius_increment_m,
                           apply_layout_grasp_pin_drawings=args.apply_layout_grasp_pin_drawing,layout_stock_pareto=args.layout_stock_pareto,
                           layout_stock_oversize_m=args.layout_stock_oversize_m,layout_stock_clearance_reserve_m=args.layout_stock_clearance_reserve_m,
                           layout_stock_envelope_m=args.layout_stock_envelope_m,layout_stock_undersize_m=args.layout_stock_undersize_m,layout_stock_undersize_corners=args.layout_stock_undersize_corners,layout_stock_joint_headroom_nm=args.layout_stock_joint_headroom_nm,layout_extra_payload_kg=args.layout_extra_payload_kg) if args.layout_profile_m else startup_torque
        report = evaluate(args.pose_rad, args.joint, args.acceleration_rad_s2,
                         payload_kg=args.payload_kg, payload_com_m=args.payload_com_m, tool_mass_kg=args.tool_mass_kg, tool_com_m=args.tool_com_m, ratio=args.ratio,
                         additional_poses=load_waypoints(args.additional_poses) if args.additional_poses else None, interior_samples=args.interior_samples, gravity_structure=args.gravity_structure,
                         forearm_stress_limit_pa=args.forearm_stress_limit_pa, tool_bending_limit_m=args.tool_bending_limit_m, forearm_walls_m=args.forearm_walls_m, forearm_wall_deviations_m=args.forearm_wall_deviation_m, export_selected_directory=args.export_selected, tcp_bending_limit=args.tcp_bending_limit, probe_length_limit=args.probe_length_limit,
                         acceleration_range_rad_s2=args.size_acceleration_range, rating_reserve=args.rating_reserve,
                         motor_ratios=args.motor_ratios, rotor_inertia_kg_m2=args.rotor_inertia_kg_m2, shaft_curve=args.shaft_curve_point, shaft_braking_curve=args.shaft_braking_curve_point, braking_power_limit_w=args.shaft_braking_power_limit_w, travel_rad=args.travel_rad, tip_floor_height_m=args.tip_floor_height_m, stroke_envelope_links=args.stroke_envelope_link, attachment_boxes=args.attachment_box, size_floor_travel=args.size_floor_travel, floor_clearance_m=args.floor_clearance_m, mount_lift_reach_m=args.mount_lift_reach_m, forearm_length_changes_m=args.forearm_length_changes_m, floor_aware_endpoint_ik=args.floor_aware_endpoint_ik, endpoint_orientation_tolerance_rad=args.endpoint_orientation_tolerance_rad, attachment_layouts=layouts, attachment_layout_loads=layout_loads, layout_forearm_wall_cases_m=args.layout_forearm_wall_case_m, layout_startup_torque=args.layout_startup_torque, layout_joint_accelerations=args.layout_joint_acceleration, size_layout_acceleration=args.size_layout_acceleration, size_layout_acceleration_scale=args.size_layout_acceleration_scale, layout_startup_forearm_stress_limit_pa=args.layout_startup_forearm_stress_limit_pa, layout_startup_tcp_bending_limit=args.layout_startup_tcp_bending_limit,
                         motor_rating_nm=args.motor_rating_nm, motor_speed_check_rad_s=args.motor_speed_check_rad_s, transmission=args.startup_transmission, running_point=args.running_point, output_speed_rad_s=args.output_speed_rad_s, speed_range_rad_s=args.size_speed_range, limits_nm=args.limits_nm, section_overrides=_parse_sections(args.compare_section))
        if args.export_layout_selection_csv:
            from .selection_csv import write_layout_selection_csv
            write_layout_selection_csv(report,args.export_layout_selection_csv)
        if args.export_layout_candidates_csv:
            from .selection_csv import write_layout_candidates_csv
            write_layout_candidates_csv(report,args.export_layout_candidates_csv)
        print(json.dumps(report,indent=2,allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
