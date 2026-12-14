"""Root normal stress and transverse free-end displacement of the two arm tubes."""

import math

import numpy as np

from core.assembly import (forward_kinematics, geometric_jacobian, gravity_vector, joint_torques,
                           position_jacobian, transform_point)


def _tcp_bending_check(bending_rows, tcp_m, limit_m):
    """First-order displacement of a rigidly attached point, expressed in tool axes."""
    samples = {}
    at_origin = not np.any(tcp_m)
    for pose, row in bending_rows.items():
        origin = np.asarray(row["displacement_tool_m"])
        from_rotation = np.cross(row["rotation_tool_rad"], tcp_m)
        total = origin + from_rotation
        magnitude = row["magnitude_m"] if at_origin else math.hypot(*total)
        if not math.isfinite(magnitude):
            raise ValueError(f"Nonfinite TCP bending at {pose}")
        samples[pose] = dict(origin_tool_m=origin.tolist(), rotation_contribution_tool_m=from_rotation.tolist(),
                             total_tool_m=total.tolist(), magnitude_m=magnitude)
    witness = max(samples, key=lambda pose:samples[pose]["magnitude_m"])
    peak = samples[witness]["magnitude_m"]
    return dict(tcp_local_m=tcp_m.tolist(), peak_m=peak, limit_m=limit_m, headroom_m=limit_m-peak,
                pose=witness, witness=samples[witness], passes=peak <= limit_m)


def tcp_tool_mass_interval(unloaded, unit_tool, tcp_m, limit_m):
    """Intersect gravity-bending TCP limits on nonnegative tool mass at fixed CoM."""
    def displacement(sample):
        translation = np.asarray(sample["displacement_tool_m"])
        return translation + np.cross(sample["rotation_tool_rad"], tcp_m)

    intervals = {
        pose: _line_sphere_interval(displacement(row), displacement(unit_tool[pose]), limit_m)
        for pose, row in unloaded.items()
    }
    empty = [pose for pose,bounds in intervals.items() if bounds is None or bounds[1] < 0]
    valid = {pose:bounds for pose,bounds in intervals.items() if bounds is not None and bounds[1] >= 0}
    low = max(0., max((bounds[0] for bounds in valid.values()), default=0.))
    high = min((bounds[1] for bounds in valid.values()), default=math.inf)
    feasible = not empty and low <= high
    return dict(feasible=feasible, minimum_kg=low if feasible else None,
                maximum_kg=high if feasible and math.isfinite(high) else None, empty_poses=empty,
                lower_poses=[pose for pose,bounds in valid.items() if not empty and bounds[0] == low],
                upper_poses=[pose for pose,bounds in valid.items() if not empty and math.isfinite(high) and bounds[1] == high])


def workpiece_structural_peaks(baseline, unit, masses, tcp, stress_limit):
    """Evaluate existing unit-load responses at the requested workpiece mass extremes."""
    tcp_peak = stress_peak = None
    for pose,row in baseline["tool_bending"]["poses"].items():
        def point(sample):
            return np.asarray(sample["displacement_tool_m"]) + np.cross(sample["rotation_tool_rad"],tcp[:3])
        offset = point(row)
        slope = point(unit["tool_bending"]["poses"][pose])
        corners = baseline["root_corner_stresses_pa"][pose]["forearm"]
        rates = unit["root_corner_stresses_pa"][pose]["forearm"]
        for mass in sorted(set(masses)):
            displacement = offset + mass*slope
            magnitude = math.hypot(*displacement)
            if tcp_peak is None or magnitude > tcp_peak["peak_m"]:
                tcp_peak = dict(peak_m=magnitude, vector_tool_m=displacement.tolist(), limit_m=float(tcp[3]),
                                headroom_m=float(tcp[3])-magnitude, pose=pose, workpiece_kg=mass)
            for corner,bias in corners.items():
                value = bias + mass*rates[corner]
                if stress_peak is None or abs(value) > stress_peak["peak_pa"]:
                    stress_peak = dict(peak_pa=abs(value),signed_pa=value,limit_pa=stress_limit,
                                       headroom_pa=stress_limit-abs(value),pose=pose,corner=corner,workpiece_kg=mass)
    return dict(tcp_bending=tcp_peak, forearm_root_normal_stress=stress_peak)


def forearm_stress_check(response, limit_pa):
    forearm = response["beam_peaks"]["forearm"]
    stress = forearm["root_normal_stress_pa"]
    return dict(peak_pa=stress, limit_pa=limit_pa, headroom_pa=limit_pa-stress,
                pose=forearm["root_normal_stress_pa_pose"], passes=stress <= limit_pa)


def _cantilever(link, distal_force, distal_moment, own_weight, modulus, *, root_components=None):
    """Local X along the tube, local Y along section height, local Z along width."""
    length = link.length_m
    props = link.genome.section_properties()
    fy, fz = distal_force[1:]
    my, mz = distal_moment[1:]
    wy, wz = own_weight[1:]
    # The tube carries its own weight uniformly along the span.
    root_my = my - length * (fz + wz / 2)
    root_mz = mz + length * (fy + wy / 2)
    axial = (distal_force[0] + own_weight[0]) / props.area_m2
    bending = abs(root_mz) / props.s_x_m3 + abs(root_my) / props.s_y_m3
    root_stress = abs(axial) + bending
    if root_components is not None:
        root_components.update(root_normal_max_pa=axial + bending, root_normal_min_pa=axial - bending,
                               axial_stress_pa=float(axial), normal_gradient_y_pa_m=float(-root_mz / props.i_x_m4),
                               normal_gradient_z_pa_m=float(root_my / props.i_y_m4))
    dy = ((fy / 3 + wy / 8) * length**3 + mz * length**2 / 2) / (modulus * props.i_x_m4)
    dz = ((fz / 3 + wz / 8) * length**3 - my * length**2 / 2) / (modulus * props.i_y_m4)
    # Small-angle rotation about local Z is dy/dx, about Y it is -dz/dx.
    rz = ((fy / 2 + wy / 6) * length**2 + mz * length) / (modulus * props.i_x_m4)
    ry = (-(fz / 2 + wz / 6) * length**2 + my * length) / (modulus * props.i_y_m4)
    return root_stress, np.array([0., dy, dz]), np.array([0., ry, rz])


def _line_sphere_interval(b, j, radius):
    """Return real t satisfying ||b + t*j|| <= radius, or None for an empty set."""
    size = math.hypot(*j)
    bend = math.hypot(*b)
    if size == 0:
        return (-math.inf, math.inf) if bend <= radius else None
    direction = j / size
    centre = -float(b @ direction)
    perpendicular = math.hypot(*np.cross(b, direction))
    if perpendicular > radius:
        return None
    half = math.sqrt(radius - perpendicular) * math.sqrt(radius + perpendicular)
    near, far = centre - half, centre + half
    # Use the product of the roots when near-equal terms are subtracted.
    if half and centre > 0:
        near = (bend - radius) * ((bend + radius) / far)
    elif half and centre < 0:
        far = (bend - radius) * ((bend + radius) / near)
    return near / size, far / size


def combined_payload_interval(envelope, unloaded, unit_load, limit_m, *, play_bounds_m=None, shared_limit_m=None):
    """Intersect the torque envelope with signed displacement bounds on payload mass."""
    if not math.isfinite(limit_m) or limit_m < 0:
        raise ValueError("Expected a finite nonnegative tool displacement limit in metres")
    if not unloaded or unloaded.keys() != unit_load.keys():
        raise ValueError("Expected matching nonempty pose sets")
    lower, upper = envelope.min_payload_kg, envelope.max_payload_kg
    low_constraint = "torque" if lower else "nonnegative_payload"
    high_constraint = "torque" if upper is not None else None
    low_pose, high_pose = None, envelope.limiting_pose
    empty = dict(feasible=False, min_payload_kg=None, max_payload_kg=None)
    if not envelope.feasible:
        return dict(**empty, reason="empty torque interval")
    for pose, row in unloaded.items():
        radius, constraint = limit_m, "displacement"
        if play_bounds_m is not None:
            remaining = shared_limit_m - play_bounds_m[pose]
            if remaining < 0:
                return dict(**empty, reason="gear play bound alone exceeds shared allowance", pose=pose)
            if remaining <= radius:
                radius, constraint = remaining, "elastic_backlash"
        interval = _line_sphere_interval(np.asarray(row["total_world_m"]),
                                         np.asarray(unit_load[pose]["total_world_m"]), radius)
        if interval is None:
            return dict(**empty, reason="displacement line misses tolerance sphere", pose=pose)
        near, far = interval
        if near > lower:
            lower, low_constraint, low_pose = near, constraint, pose
        if math.isfinite(far) and (upper is None or far < upper):
            upper, high_constraint, high_pose = far, constraint, pose
        if upper is not None and upper < lower:
            return dict(**empty, reason="payload intervals do not overlap", pose=pose)
    return dict(feasible=True, min_payload_kg=lower, max_payload_kg=upper,
                min_constraint=low_constraint, max_constraint=high_constraint,
                min_pose=low_pose, max_pose=high_pose)


def _clip_signed_stress(result, bias, slope, negative, positive, pose, location, constraint, modes):
    """Intersect a mass interval with one signed affine stress observation."""
    if slope == 0:
        if -negative <= bias <= positive:
            return
        result.update(feasible=False, min_payload_kg=None, max_payload_kg=None,
                      reason=f"Payload-independent {constraint.replace('_',' ')} exceeds its limit", pose=pose,
                      stress_witness=dict(**location, signed_stress_pa=bias, stress_side=modes[1] if bias >= 0 else modes[0],
                                          allowable_pa=negative if bias < 0 else positive))
        return
    roots = sorted((((-negative-bias)/slope,modes[0],negative),((positive-bias)/slope,modes[1],positive)))
    for side,(mass,mode,allowable) in zip(("min","max"),roots):
        key = side+"_payload_kg"
        prior = result[key]
        if (side == "min" and mass > prior) or (side == "max" and (prior is None or mass < prior)):
            result.update({key:mass, side+"_constraint":constraint, side+"_pose":pose})
            # Replace any earlier stress witness for the same bound.
            result.pop(side+"_corner",None)
            result.pop(side+"_shear",None)
            field = "_corner" if constraint == "root_normal_stress" else "_shear"
            result[side+field] = dict(**location,bias_pa=bias,slope_pa_per_kg=slope,
                    signed_stress_pa=bias+mass*slope,stress_side=mode,allowable_pa=allowable)
    low,high = result["min_payload_kg"],result["max_payload_kg"]
    if high is not None and low > high:
        result.update(feasible=False, min_payload_kg=None,max_payload_kg=None,pose=pose,
                      reason=f"{constraint.replace('_',' ').capitalize()} and other payload intervals do not overlap",
                      stress_witness=dict(**location,bias_pa=bias,slope_pa_per_kg=slope,
                                          conflicting_min_kg=low,conflicting_max_kg=high))


def root_stress_payload_interval(base_interval, unloaded, unit_load, limit_pa, *, tension=None, compression=None):
    """Bound signed axial-plus-bending stresses at matching physical root corners."""
    if any(not math.isfinite(v) or v < 0 for v in (limit_pa, tension, compression) if v is not None):
        raise ValueError("Root normal stress limits must be finite nonnegative magnitudes")
    tension = limit_pa if tension is None else min(limit_pa,tension)
    compression = limit_pa if compression is None else min(limit_pa,compression)
    result = dict(base_interval)
    for pose, links in unloaded.items():
        for link, corners in links.items():
            for corner, bias in corners.items():
                if not result["feasible"]:
                    return result
                _clip_signed_stress(result,bias,unit_load[pose][link][corner],compression,tension,pose,
                                    dict(link=link,corner=corner),"root_normal_stress",("compression","tension"))
    return result


def structural_tool_x_interval(holding, origin, shifted, nominal_x, tcp, stress_limit):
    """Intersect signed CoM-X holding bounds with affine gravity beam responses."""
    if not holding["feasible"]:
        return dict(feasible=False, reason="holding_torque", holding=holding, minimum_x_m=None, maximum_x_m=None)
    low = holding["minimum_x_m"] if holding["minimum_x_m"] is not None else -math.inf
    high = holding["maximum_x_m"] if holding["maximum_x_m"] is not None else math.inf
    lower = dict(criterion="holding_torque", witnesses=holding["lower_limiting_joints"]) if math.isfinite(low) else None
    upper = dict(criterion="holding_torque", witnesses=holding["upper_limiting_joints"]) if math.isfinite(high) else None
    def clip(bounds, witness):
        nonlocal low, high, lower, upper
        if bounds is None:
            return False
        near,far = bounds
        if near > low:
            low, lower = near, witness
        if far < high:
            high, upper = far, witness
        return low <= high

    for pose,row in origin["tool_bending"]["poses"].items():
        if tcp is not None:
            def point(r):
                return np.asarray(r["displacement_tool_m"]) + np.cross(r["rotation_tool_rad"],tcp[:3])
            b = point(row)
            slope = point(shifted["tool_bending"]["poses"][pose]) - b
            witness = dict(criterion="tcp_bending",pose=pose)
            if not clip(_line_sphere_interval(b,slope,tcp[3]), witness):
                return dict(feasible=False,minimum_x_m=None,maximum_x_m=None,conflict=witness,lower=lower,upper=upper)
        if stress_limit is not None:
            for corner,b in origin["root_corner_stresses_pa"][pose]["forearm"].items():
                slope = shifted["root_corner_stresses_pa"][pose]["forearm"][corner] - b
                if slope:
                    bounds = sorted(((-stress_limit-b)/slope, (stress_limit-b)/slope))
                else:
                    bounds = (-math.inf,math.inf) if abs(b) <= stress_limit else None
                witness = dict(criterion="forearm_root_normal_stress", pose=pose, corner=corner,
                               signed_bias_pa=b, signed_slope_pa_per_m=slope)
                if not clip(bounds,witness):
                    return dict(feasible=False,minimum_x_m=None,maximum_x_m=None,conflict=witness,lower=lower,upper=upper)
    return dict(feasible=True, minimum_x_m=low if math.isfinite(low) else None,
                maximum_x_m=high if math.isfinite(high) else None, lower=lower, upper=upper,
                nominal_x_m=nominal_x, nominal_passes=bool(low <= nominal_x <= high),
                positive_x_headroom_m=high-nominal_x if math.isfinite(high) else None)


def tcp_and_forearm_tool_mass_interval(tcp, unloaded, unit_tool, limit_pa):
    """Clip TCP tool mass capacity using the same forearm corner at both loads."""
    if not tcp["feasible"]:
        return dict(tcp, reason="No tool mass meets all TCP bending limits")
    base = dict(feasible=True, min_payload_kg=tcp["minimum_kg"], max_payload_kg=tcp["maximum_kg"],
                min_constraint="tcp_bending" if tcp["lower_poses"] else "nonnegative_mass",
                max_constraint="tcp_bending" if tcp["maximum_kg"] is not None else None,
                min_pose=next(iter(tcp["lower_poses"]),None), max_pose=next(iter(tcp["upper_poses"]),None))
    def forearm_corners(response):
        return {pose:{"forearm":links["forearm"]} for pose,links in response["root_corner_stresses_pa"].items()}
    result = root_stress_payload_interval(base, forearm_corners(unloaded), forearm_corners(unit_tool), limit_pa)
    result["minimum_kg"] = result.pop("min_payload_kg")
    result["maximum_kg"] = result.pop("max_payload_kg")
    return result


def intersect_tool_holding(structure, holding):
    """Combine structural and actuator limits without changing either source record."""
    if not structure["feasible"]:
        return dict(structure)
    if not holding.feasible:
        return dict(feasible=False, minimum_kg=None, maximum_kg=None, reason="No tool mass satisfies all holding ratings")
    lower = structure["minimum_kg"]
    upper = structure["maximum_kg"]
    result = dict(structure)
    if holding.min_payload_kg > lower:
        lower = holding.min_payload_kg
        result.update(min_constraint="holding_torque", min_joint=holding.min_limiting_joint, min_pose=holding.min_limiting_pose)
        result.pop("min_corner",None)
    if holding.max_payload_kg is not None and (upper is None or holding.max_payload_kg < upper):
        upper = holding.max_payload_kg
        result.update(max_constraint="holding_torque", max_joint=holding.limiting_joint, max_pose=holding.limiting_pose)
        result.pop("max_corner",None)
    if upper is not None and lower > upper:
        return dict(result, feasible=False, minimum_kg=None, maximum_kg=None, conflicting_min_kg=lower,
                    conflicting_max_kg=upper, reason="Structural and holding intervals do not overlap")
    return dict(result, minimum_kg=lower, maximum_kg=upper)


def torsional_shear_payload_interval(base_interval, unloaded, unit_load, limit_pa):
    """Intersect both signed wall shear limits for each closed tube and sampled pose."""
    if not math.isfinite(limit_pa) or limit_pa < 0:
        raise ValueError("Torsional shear limit must be finite and nonnegative")
    result = dict(base_interval)
    for pose, case in unloaded.items():
        for link, tube in case["tubes"].items():
            if not result["feasible"]:
                return result
            _clip_signed_stress(result,tube["shear_stress_pa"],unit_load[pose]["tubes"][link]["shear_stress_pa"],
                                limit_pa,limit_pa,pose,dict(link=link),"tube_torsional_shear",("negative","positive"))
    return result


def von_mises_payload_interval(base_interval, unloaded, unit_load, limit_pa):
    """Intersect same-corner (normal, sqrt(3)*torsional shear) stress disks over mass."""
    if not math.isfinite(limit_pa) or limit_pa < 0:
        raise ValueError("Von Mises limit must be finite and nonnegative")
    result = dict(base_interval)
    if not result["feasible"]:
        return result
    for pose, links in unloaded["root_corner_stresses_pa"].items():
        for link, corners in links.items():
            shear = unloaded["tool_with_tube_torsion"]["poses"][pose]["tubes"][link]["shear_stress_pa"]
            shear_slope = unit_load["tool_with_tube_torsion"]["poses"][pose]["tubes"][link]["shear_stress_pa"]
            for corner, normal in corners.items():
                normal_slope = unit_load["root_corner_stresses_pa"][pose][link][corner]
                bias = np.array([normal, math.sqrt(3.)*shear, 0.])
                slope = np.array([normal_slope, math.sqrt(3.)*shear_slope, 0.])
                interval = _line_sphere_interval(bias,slope,limit_pa)
                details = dict(link=link, corner=corner, normal_bias_pa=normal, shear_bias_pa=shear,
                               normal_slope_pa_per_kg=normal_slope, shear_slope_pa_per_kg=shear_slope,
                               allowable_pa=limit_pa)
                if interval is None:
                    result.update(feasible=False,min_payload_kg=None,max_payload_kg=None,pose=pose,
                                  reason="Root von Mises stress has no feasible mass",stress_witness=details)
                    return result
                for side, mass in zip(("min","max"),interval):
                    key = side+"_payload_kg"
                    prior = result[key]
                    if (side == "min" and mass > prior) or (side == "max" and math.isfinite(mass)
                                                            and (prior is None or mass < prior)):
                        sigma,tau = normal+mass*normal_slope, shear+mass*shear_slope
                        for old in ("_corner","_shear"):
                            result.pop(side+old,None)
                        result.update({key:mass,side+"_constraint":"root_von_mises",side+"_pose":pose,
                            side+"_von_mises":dict(**details, signed_normal_pa=sigma,signed_shear_pa=tau,
                                                   von_mises_pa=math.hypot(sigma,math.sqrt(3.)*tau))})
                low,high = result["min_payload_kg"],result["max_payload_kg"]
                if high is not None and low > high:
                    result.update(feasible=False,min_payload_kg=None,max_payload_kg=None,pose=pose,
                                  reason="Root von Mises and other payload intervals do not overlap",
                                  stress_witness=dict(**details,conflicting_min_kg=low,conflicting_max_kg=high))
                    return result
    return result


def stiffness_scale_interval(bending, compliance, limit_m):
    """Intersect ||b + j / scale|| <= limit_m for finite positive scales."""
    if not math.isfinite(limit_m) or limit_m < 0:
        raise ValueError("Expected a finite nonnegative tool displacement limit in metres")
    if not bending or bending.keys() != compliance.keys():
        raise ValueError("Expected matching nonempty pose sets")
    lower, upper = 0., math.inf  # Reciprocal stiffness scale.
    limiting_min = limiting_max = None

    def infeasible(reason, pose):
        return dict(feasible=False, reason=reason, pose=pose, min_scale=None, max_scale=None,
                    min_scale_pose=limiting_min, max_scale_pose=limiting_max)

    for pose in bending:
        b = np.asarray(bending[pose]["total_world_m"], dtype=float)
        j = np.asarray(compliance[pose]["joints_world_m"], dtype=float)
        if any(v.shape != (3,) or not np.isfinite(v).all() for v in (b, j)):
            raise ValueError(f"Invalid displacement vector at {pose!r}")
        interval = _line_sphere_interval(b, j, limit_m)
        if interval is None:
            return infeasible("displacement line misses tolerance sphere", pose)
        near, far = interval
        if near > lower:
            lower, limiting_max = near, pose
        if far < upper:
            upper, limiting_min = far, pose
        if upper <= 0 or lower > upper:
            return infeasible("no common finite positive stiffness scale", pose)
    return dict(feasible=True, min_scale=1 / upper,
                max_scale=1 / lower if lower else None,
                min_scale_pose=limiting_min, max_scale_pose=limiting_max)


def single_joint_intervals(bending, compliance, stiffness, limit_m):
    """Vary one output spring while holding all other spring rates fixed."""
    result = {}
    for name, rate in stiffness.items():
        fixed, variable = {}, {}
        for pose, beam in bending.items():
            parts = compliance[pose]["per_joint_world_m"]
            others = [beam["total_world_m"], *(v for key, v in parts.items() if key != name)]
            fixed[pose] = {"total_world_m": [math.fsum(axis) for axis in zip(*others)]}
            variable[pose] = {"joints_world_m": parts[name]}
        interval = stiffness_scale_interval(fixed, variable, limit_m)
        for edge in ("min", "max"):
            factor = interval[f"{edge}_scale"]
            interval[f"{edge}_stiffness_nm_rad"] = rate * factor if factor is not None else None
        result[name] = interval
    return result


def beam_response(arm, poses, material, target_kg, tool_mass_kg, tool_com_m,
                  joint_stiffness_nm_rad=None, *, include_link_weight=True, tube_torsion=False, root_corners=False,
                  payload_com_m=(0., 0., 0.), report_holding_torques=False, beam_axial_limit_m=None):
    """Sample gravity loads in the six-axis arm using its rigid forward kinematics."""
    if beam_axial_limit_m is not None and (not math.isfinite(beam_axial_limit_m) or beam_axial_limit_m < 0):
        raise ValueError("Axial and bending displacement limit must be finite and nonnegative")
    gravity = gravity_vector()
    members = [arm.link(j.child) for j in arm.ordered_joints()]
    density = material.density_kg_m3
    masses = {link.name: link.mass_kg(density) if include_link_weight else 0. for link in members}
    peaks = {}
    tool_samples = {}
    torsion_samples = {}
    axial_samples = {}
    corner_samples = {}
    torque_samples = {}
    combined = {}
    if joint_stiffness_nm_rad is not None:
        stiffness = np.asarray(joint_stiffness_nm_rad, dtype=float)
        if (stiffness.shape != (arm.dof,) or not np.isfinite(stiffness).all()
                or np.any(stiffness <= 0)):
            raise ValueError(f"Expected {arm.dof} positive finite joint stiffnesses in N m/rad")
    for pose_name, q in poses.items():
        pose = forward_kinematics(arm, q)
        direct = np.zeros(3)
        from_rotation = np.zeros(3)
        tool_rotation = np.zeros(3)
        torsion_rotation = np.zeros(3)
        torsion_translation = np.zeros(3)
        tube_twists = {}
        corner_stresses = {}
        axial_tubes = {}
        # All forces are parallel to gravity. Accumulate distal mass and its
        # first moment in world coordinates, starting with payload and gripper.
        mass = target_kg + tool_mass_kg
        payload_center = transform_point(pose.tool, payload_com_m)
        first_moment = (target_kg * payload_center
                        + tool_mass_kg * transform_point(pose.tool, tool_com_m))
        for link in reversed(members):
            frame = pose.link_transforms[link.name]
            if link.name in ("upper_arm", "forearm"):
                world_to_local = frame[:3, :3].T
                end = transform_point(frame, (link.length_m, 0., 0.))
                end_moment = np.cross(first_moment - mass * end, gravity)
                if tube_torsion:
                    section = link.genome.section
                    t = section.wall_thickness_m
                    h, w = section.outer_height_m - t, section.outer_width_m - t
                    area = h * w
                    torsion_constant = 4 * area**2 * t / (2 * (h + w))
                    torque = float(world_to_local[0] @ end_moment)
                    angle = torque * link.length_m / (material.shear_modulus_pa * torsion_constant)
                    turn = frame[:3, 0] * angle
                    torsion_rotation += turn
                    torsion_translation += np.cross(turn, pose.tool_position() - end)
                    tube_twists[link.name] = dict(axial_torque_nm=torque, twist_rad=angle,
                                                 shear_stress_pa=torque / (2 * area * t))
                local_g = world_to_local @ gravity
                if beam_axial_limit_m is not None:
                    # Axial force varies linearly from the root to the distal end.
                    axial_root = (mass + masses[link.name]) * local_g[0]
                    axial_end = mass * local_g[0]
                    rigidity = material.axial_modulus_pa() * link.genome.section_properties().area_m2
                    elongation = (axial_root + axial_end) * link.length_m / (2 * rigidity)
                    axial_tubes[link.name] = dict(root_force_n=float(axial_root), distal_force_n=float(axial_end),
                            elongation_m=float(elongation), world_m=(frame[:3,0]*elongation).tolist())
                components = tube_twists.get(link.name, {})
                stress, translation, rotation = _cantilever(
                    link, mass * local_g, world_to_local @ end_moment,
                    masses[link.name] * local_g, material.axial_modulus_pa(),
                    root_components=components if root_corners or tube_torsion else None)
                if root_corners:
                    section = link.genome.section
                    by = components["normal_gradient_y_pa_m"] * section.outer_height_m / 2
                    bz = components["normal_gradient_z_pa_m"] * section.outer_width_m / 2
                    axial = components["axial_stress_pa"]
                    corner_stresses[link.name] = {"-y,-z": axial-by-bz, "-y,+z": axial-by+bz,
                                                  "+y,-z": axial+by-bz, "+y,+z": axial+by+bz}
                if tube_torsion:
                    tube = tube_twists[link.name]
                    shear = tube["shear_stress_pa"]
                    # Largest principal stress increases with axial normal stress.
                    # Compression magnitude increases as the normal stress decreases.
                    for key, normal in (("tension", tube["root_normal_max_pa"]),
                                        ("compression", -tube["root_normal_min_pa"])):
                        half = normal / 2
                        radius = math.hypot(half, shear)
                        # Avoid cancellation when a large opposing normal load dominates.
                        magnitude = half + radius if half >= 0 else abs(shear) * (abs(shear) / (radius - half))
                        tube[f"principal_{key}_pa"] = float(magnitude if key == "tension" else -magnitude)
                    tube["root_normal_stress_pa"] = stress
                    tube["root_von_mises_pa"] = math.hypot(stress, math.sqrt(3.) * tube["shear_stress_pa"])
                displacement = np.linalg.norm(translation)
                direct += world_to_local.T @ translation
                world_rotation = world_to_local.T @ rotation
                tool_rotation += world_rotation
                from_rotation += np.cross(world_rotation, pose.tool_position() - end)
                if not math.isfinite(stress) or not math.isfinite(displacement):
                    raise ValueError(f"Nonfinite beam response for {link.name}")
                peak = peaks.setdefault(link.name, {})
                compression = max(0., -(mass + masses[link.name]) * local_g[0])
                for key, value in (("root_axial_compression_n", compression), ("root_normal_stress_pa", stress),
                                   ("tip_transverse_deflection_m", displacement)):
                    if key not in peak or value > peak[key]:
                        peak[key] = float(value)
                        peak[key + "_pose"] = pose_name
            mass += masses[link.name]
            first_moment += masses[link.name] * transform_point(frame, link.com_local())
        if root_corners:
            corner_samples[pose_name] = corner_stresses
        total = direct + from_rotation
        if axial_tubes:
            extension = np.sum([row["world_m"] for row in axial_tubes.values()],axis=0)
            full_beam = total + extension
            size = math.hypot(*full_beam)
            if not math.isfinite(size):
                raise ValueError("Nonfinite axial and bending displacement")
            axial_samples[pose_name] = dict(tubes=axial_tubes, axial_world_m=extension.tolist(),
                    bending_world_m=total.tolist(), total_world_m=full_beam.tolist(), magnitude_m=size)
        magnitude = math.hypot(*total)
        if not math.isfinite(magnitude):
            raise ValueError(f"Nonfinite tool bending displacement at {pose_name}")
        tool_samples[pose_name] = dict(
            direct_world_m=direct.tolist(), from_rotation_world_m=from_rotation.tolist(),
            total_world_m=total.tolist(), displacement_tool_m=(pose.tool[:3, :3].T @ total).tolist(),
            magnitude_m=magnitude, rotation_world_rad=tool_rotation.tolist(),
            rotation_tool_rad=(pose.tool[:3, :3].T @ tool_rotation).tolist())
        if joint_stiffness_nm_rad is not None or report_holding_torques:
            # Holding torque opposes gravity. Passive twist follows the load.
            holding = joint_torques(arm, q, density, include_gravity=include_link_weight)
            if target_kg:
                holding -= position_jacobian(arm, q, point_world=payload_center).T @ (target_kg * gravity)
            if tool_mass_kg:
                tool_com = transform_point(pose.tool, tool_com_m)
                holding -= position_jacobian(arm, q, point_world=tool_com).T @ (tool_mass_kg * gravity)
            if report_holding_torques:
                torque_samples[pose_name] = {j.name:float(t) for j,t in zip(arm.actuated_joints(),holding,strict=True)}
        if joint_stiffness_nm_rad is not None:
            twists = -holding / stiffness
            jac = geometric_jacobian(arm, q)
            contributions = (jac[:3] * twists).T
            full_rotation = tool_rotation + jac[3:] @ twists
            joints_world = contributions.sum(axis=0)
            full = total + joints_world
            magnitude = math.hypot(*full)
            if not np.isfinite(twists).all() or not math.isfinite(magnitude):
                raise ValueError(f"Nonfinite joint compliance response at {pose_name}")
            combined[pose_name] = dict(twist_rad=twists.tolist(), rotation_world_rad=full_rotation.tolist(),
                                       rotation_tool_rad=(pose.tool[:3, :3].T @ full_rotation).tolist(),
                                       per_joint_world_m={j.name: v.tolist() for j, v in
                                                          zip(arm.actuated_joints(), contributions, strict=True)},
                                       joints_world_m=joints_world.tolist(),
                                       total_world_m=full.tolist(), magnitude_m=magnitude,
                                       displacement_tool_m=(pose.tool[:3, :3].T @ full).tolist())
        if tube_torsion:
            offset = torsion_translation + (full if joint_stiffness_nm_rad is not None else total)
            angle = torsion_rotation + (full_rotation if joint_stiffness_nm_rad is not None else tool_rotation)
            if not np.isfinite(offset).all() or not np.isfinite(angle).all():
                raise ValueError(f"Nonfinite tube torsion response at {pose_name}")
            torsion_samples[pose_name] = dict(
                total_world_m=offset.tolist(), magnitude_m=math.hypot(*offset),
                displacement_tool_m=(pose.tool[:3, :3].T @ offset).tolist(),
                rotation_world_rad=angle.tolist(), rotation_tool_rad=(pose.tool[:3, :3].T @ angle).tolist(),
                torsion_rotation_world_rad=torsion_rotation.tolist(),
                torsion_displacement_world_m=torsion_translation.tolist(), tubes=tube_twists)
    peak_pose = max(tool_samples, key=lambda key: tool_samples[key]["magnitude_m"])
    result = dict(beam_peaks=peaks, tool_bending=dict(
        poses=tool_samples, peak_pose=peak_pose, peak_m=tool_samples[peak_pose]["magnitude_m"]))
    if axial_samples:
        peak = max(axial_samples,key=lambda name:axial_samples[name]["magnitude_m"])
        demand = axial_samples[peak]["magnitude_m"]
        result["tool_with_beam_axial_strain"] = dict(poses=axial_samples, peak_pose=peak, peak_m=demand,
                allowable_m=beam_axial_limit_m, spare_m=beam_axial_limit_m-demand, passes=demand <= beam_axial_limit_m)
    if report_holding_torques:
        result["holding_torques_nm"] = torque_samples
    if root_corners:
        result["root_corner_stresses_pa"] = corner_samples
    if combined:
        peak = max(combined, key=lambda key: combined[key]["magnitude_m"])
        result["tool_with_joint_compliance"] = dict(
            poses=combined, peak_pose=peak, peak_m=combined[peak]["magnitude_m"])
    if torsion_samples:
        peak = max(torsion_samples, key=lambda key: torsion_samples[key]["magnitude_m"])
        result["tool_with_tube_torsion"] = dict(
            poses=torsion_samples, peak_pose=peak, peak_m=torsion_samples[peak]["magnitude_m"])
    return result


def beam_peaks(arm, poses, material, target_kg, tool_mass_kg, tool_com_m):
    """Return per-link maxima from the static bending calculation."""
    return beam_response(arm, poses, material, target_kg, tool_mass_kg, tool_com_m)["beam_peaks"]
