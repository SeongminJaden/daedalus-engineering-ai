"""Screen a six-axis arm at named joint poses and optional intermediate samples."""
import argparse
from dataclasses import asdict
from functools import partial, lru_cache
import json
import math
import numpy as np
from pathlib import Path

from core.assembly import (forward_kinematics, geometric_jacobian, gravity_vector, joint_torques,
                           position_jacobian, static_payload_envelope, transform_point)
from core.assembly.payload import _rated_interval
from core.materials import get_material
from .arm import Section, build_arm, starting_sections, stretched_pose
from .payload_bending import (workpiece_structural_peaks, _tcp_bending_check, structural_tool_x_interval, intersect_tool_holding, tcp_and_forearm_tool_mass_interval, tcp_tool_mass_interval, forearm_stress_check, beam_response, combined_payload_interval, root_stress_payload_interval, single_joint_intervals,
                              stiffness_scale_interval, torsional_shear_payload_interval, von_mises_payload_interval)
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


def _section_changes(sections, overrides):
    if not isinstance(overrides, dict) or not overrides:
        raise ValueError("Provide at least one named Section override")
    for name, section in overrides.items():
        if name not in sections:
            raise ValueError(f"Unknown link {name!r}. Choose from {', '.join(sections)}")
        if not isinstance(section, Section) or any(
                type(v) not in (int, float) or not math.isfinite(v) or v <= 0
                for v in asdict(section).values()):
            raise ValueError(f"Expected finite positive section dimensions in metres for {name}")
        reason = section.genome(SPEC.materials["link"]).validity_reason()
        if reason:
            raise ValueError(f"Invalid section for {name}: {reason}")
    return {name: dict(baseline=asdict(sections[name]), candidate=asdict(section))
            for name, section in overrides.items()}


def _wall_deviations(gauges, entries):
    deviations = {}
    for entry in entries or ():
        if len(entry) != 3:
            raise ValueError("Wall deviation needs nominal gauge and signed minimum and maximum deviations")
        wall, low, high = entry
        if wall not in gauges or wall in deviations or not all(math.isfinite(v) for v in entry) or low > high:
            raise ValueError("Wall deviations need distinct catalog gauges and finite ordered deviations")
        deviations[wall] = (low, high)
    return deviations


def _assess_wall_endpoints(assess_wall, wall, deviations):
    option = dict(assess_wall(wall))
    if wall in deviations:
        low, high = deviations[wall]
        endpoints = {name:assess_wall(wall+offset) for name,offset in (("minimum",low),("maximum",high))}
        option.update(nominal_eligible=option["eligible"], signed_deviations_m=[low,high], endpoints=endpoints,
                      eligible=option["eligible"] and all(row["eligible"] for row in endpoints.values()))
    return option


def _common_tool_x(option):
    stock = {"nominal":option, **option.get("endpoints",{})}
    key = "structural_and_holding_tool_com_x_interval"
    failed = [dict(stock=name,wall_m=row["wall_m"],interval=row[key]) for name,row in stock.items()
              if not row[key]["feasible"]]
    if failed:
        return dict(feasible=False,minimum_x_m=None,maximum_x_m=None,empty_stock=failed)
    limits = {}
    for side, field, extremum in (("lower","minimum_x_m",max), ("upper","maximum_x_m",min)):
        values = [row[key][field] for row in stock.values() if row[key][field] is not None]
        bound = extremum(values) if values else None
        limits[field] = bound
        limits[side+"_witnesses"] = [dict(stock=name,wall_m=row["wall_m"],bound_m=bound,**row[key][side])
            for name,row in stock.items() if bound is not None and row[key][field] == bound]
    lo,hi = limits["minimum_x_m"],limits["maximum_x_m"]
    feasible = bool(lo is None or hi is None or lo <= hi)
    if not feasible:
        limits.update(minimum_x_m=None, maximum_x_m=None)
    return dict(feasible=feasible, **limits)


def _common_workpiece_holding(cases, requested):
    empty = [location for location,env in cases if not env.feasible]
    if empty:
        return dict(feasible=False,minimum_kg=None,maximum_kg=None,target_passes=False,empty_cases=empty)
    low = max(env.min_payload_kg for _,env in cases)
    high = min((env.max_payload_kg for _,env in cases if env.max_payload_kg is not None),default=None)
    feasible = high is None or low <= high
    return dict(feasible=feasible, minimum_kg=low if feasible else None, maximum_kg=high if feasible else None,
                target_passes=feasible and low <= requested and (high is None or requested <= high),
                lower_witnesses=[dict(**loc,joint=e.min_limiting_joint,pose=e.min_limiting_pose,bound_kg=low)
                                 for loc,e in cases if e.min_limiting_joint and e.min_payload_kg == low],
                upper_witnesses=[dict(**loc,joint=e.limiting_joint,pose=e.limiting_pose,bound_kg=high)
                                 for loc,e in cases if high is not None and e.max_payload_kg == high])


def _common_workpiece_structure(cases, requested):
    failures = [dict(**loc,interval=row) for loc,row in cases if not row["feasible"]]
    if failures:
        return dict(feasible=False, minimum_kg=None, maximum_kg=None, target_passes=False, empty_cases=failures)
    result = {}
    for side,field,key,fn in (("lower","minimum_kg","min",max),("upper","maximum_kg","max",min)):
        bound = fn((row[field] for _,row in cases if row[field] is not None), default=None)
        result[field] = bound
        result[side+"_witnesses"] = [dict(**loc,criterion=row[key+"_constraint"],pose=row[key+"_pose"],
                joint=row.get(key+"_joint"),corner=row.get(key+"_corner"),bound_kg=bound) for loc,row in cases
                if bound is not None and row[field] == bound and row[key+"_pose"] is not None]
    lo,hi = result["minimum_kg"],result["maximum_kg"]
    result.update(feasible=hi is None or lo <= hi, target_passes=lo <= requested and (hi is None or requested <= hi))
    if not result["feasible"]:
        result.update(minimum_kg=None,maximum_kg=None)
    return result


def _forearm_gap_check(samples, required):
    contacts, per_pose = [], {}
    for pose, limit in required.items():
        sample = samples[pose]
        closest = sample["forearm_minimum"]
        contacts.extend(dict(pose=pose, **pair) for pair in sample["contact_or_overlap"] if "forearm" in pair["links"])
        per_pose[pose] = dict(required_m=limit, headroom_m=closest["distance_m"]-limit, **closest)
    pose = min(per_pose,key=lambda name:per_pose[name]["headroom_m"])
    row = per_pose[pose]
    return dict(required_m=row["required_m"], headroom_m=row["headroom_m"], governing=dict(pose=pose, **row),
                passes=not contacts and row["headroom_m"] >= 0, contacts=contacts, poses=per_pose)


def _parse_sections(rows):
    if not rows:
        return None
    overrides = {}
    for name, height, width, wall in rows:
        if name in overrides:
            raise ValueError(f"Duplicate section override for {name!r}")
        overrides[name] = Section(float(height), float(width), float(wall))
    return overrides


def default_waypoints():
    return {"extended": stretched_pose().tolist(), "bent": [0, .5, -1, 0, .5, 0]}


def _pose_play(poses, elastic_play_spans, elastic_play_limit_m):
    play = {}
    if elastic_play_spans is not None or elastic_play_limit_m is not None:
        if not elastic_play_spans or elastic_play_limit_m is None:
            raise ValueError("Supply joint backlash spans and a combined elastic-play position allowance")
        from .backlash_sweep import backlash_sweep
        # Section substitutions preserve the rigid chain's joint origins and lengths.
        play = {name: backlash_sweep(elastic_play_spans, elastic_play_limit_m, waypoints={name:q})
                for name,q in poses.items()}
    return play


def _elastic_play_budget(response, play, limit):
    rows = {}
    for name, values in response["poses"].items():
        elastic = values["magnitude_m"]
        bound = play[name]["continuous_play_upper_bound"]["error_m"]
        sample = play[name]["observed_corner_max"]
        combined = [u + (x-x0) for u,x,x0 in zip(values["total_world_m"], sample["tcp_m"], sample["nominal_tcp_m"])]
        observed = math.hypot(*combined)
        rows[name] = dict(elastic_m=elastic, backlash_bound_m=bound, combined_bound_m=math.fsum((elastic,bound)),
                          sampled_combined_m=observed, sampled_offsets_rad=sample["offsets_rad"])
    peak = max(rows, key=lambda name: rows[name]["combined_bound_m"])
    witness = max(rows, key=lambda name: rows[name]["sampled_combined_m"])
    upper = rows[peak]["combined_bound_m"]
    verdict = ("bounded_within_limit" if upper <= limit else
               "observed_exceedance" if rows[witness]["sampled_combined_m"] > limit else "inconclusive")
    return dict(allowable_m=limit, peak_bound_m=upper, governing_pose=peak, witness_pose=witness,
                bound_headroom_m=limit-upper, verdict=verdict, poses=rows)


def _paired_structure(baseline, candidate):
    stresses = {}
    for pose, links in baseline["root_corner_stresses_pa"].items():
        for link, corners in links.items():
            for corner, before in corners.items():
                after = candidate["root_corner_stresses_pa"][pose][link][corner]
                delta = abs(after) - abs(before)
                if link not in stresses or delta > stresses[link]["delta_magnitude_pa"]:
                    stresses[link] = dict(pose=pose, corner=corner, baseline_signed_pa=before,
                                          candidate_signed_pa=after, delta_magnitude_pa=delta)
    before = baseline["tool_bending"]["poses"]
    after = candidate["tool_bending"]["poses"]
    pose = max(before, key=lambda name:after[name]["magnitude_m"] - before[name]["magnitude_m"])
    return dict(root_stress_by_link=stresses, tool_bending=dict(pose=pose,
                baseline_m=before[pose]["magnitude_m"], candidate_m=after[pose]["magnitude_m"],
                delta_m=after[pose]["magnitude_m"] - before[pose]["magnitude_m"]))


def _holding_tool_x(design, poses, density, limits, margin, payload_kg, payload_com, tool_kg, tool_com):
    g = gravity_vector()
    names = [joint.name for joint in design.actuated_joints()]
    cases, biases, slopes, caps = [], [], [], []
    for pose,q in poses.items():
        frame = forward_kinematics(design,q).tool
        bias = joint_torques(design,q,density)
        for mass,point in ((payload_kg,payload_com),(tool_kg,(0.,tool_com[1],tool_com[2]))):
            jac = position_jacobian(design,q,point_world=transform_point(frame,point))
            bias -= jac.T @ (mass*g)
        # Moving the tool mass by dx adds only the moment (R ex dx) × (m g).
        moment_per_m = np.cross(frame[:3,0],tool_kg*g)
        rates = -geometric_jacobian(design,q)[3:,:].T @ moment_per_m
        for joint,offset,rate in zip(names,bias,rates,strict=True):
            cases.append((pose,joint))
            biases.append(offset)
            slopes.append(rate)
            caps.append(limits[joint]/margin)
    interval = _rated_interval(cases,biases,slopes,caps,"x_m")
    for key in ("lower_limiting_joints","upper_limiting_joints","constant_overloads"):
        interval[key] = [dict(pose=p,joint=j) for p,j in interval[key]]
    x = tool_com[0]
    lo, hi = interval["minimum_x_m"], interval["maximum_x_m"]
    interval.update(nominal_x_m=x, nominal_passes=interval["feasible"] and (lo is None or lo <= x) and (hi is None or x <= hi),
                    positive_x_headroom_m=None if hi is None else hi-x)
    return interval


def screen(limits_nm, target_kg=SPEC.payload_kg, margin=SPEC.torque_margin, *,
           tool_mass_kg=0.0, tool_com_m=(0.0, 0.0, 0.0), payload_com_m=(0., 0., 0.),
           waypoints=None, interior_samples=0, section_overrides=None, compare_structural_response=False, joint_stiffness_nm_rad=None,
           tool_displacement_limit_m=None, report_tube_torsion=False, candidate_capacity_check=None, candidate_root_stress_limit_pa=None, candidate_play_capacity=None,
           root_normal_limits=None, report_root_corners=False, report_holding_torques=False, elastic_play_spans=None, elastic_play_limit_m=None, beam_axial_limit_m=None, beam_axial_capacity=False, beam_axial_stress_limit_pa=None, beam_axial_shear_limit_pa=None, beam_axial_von_mises_limit_pa=None, report_column_loads=False, report_plate_loads=False, tcp_bending_limit=None, forearm_stress_limit_pa=None, size_tool_mass=False, forearm_walls_m=None, forearm_wall_deviations_m=None, forearm_profiles_m=None, check_selected_clearance=False, min_forearm_gap_m=None, pose_forearm_gaps=None, export_selected_directory=None, size_tool_com_x=False, tool_com_x_tolerance_m=None, workpiece_mass_tolerance_kg=None):
    """Screen the reference arm and optionally one combination of link sections.

    report_tube_torsion adds a separate forward response for the wall selector.
    Its optional stiffness sizing retains the original bending-and-joint model.
    candidate_capacity_check selects the displacement response key and tolerance
    for a torque-and-displacement payload interval on the candidate geometry.
    """
    if workpiece_mass_tolerance_kg is not None:
        if (forearm_walls_m is None or not math.isfinite(workpiece_mass_tolerance_kg)
                or not 0 <= workpiece_mass_tolerance_kg <= target_kg):
            raise ValueError("Workpiece mass tolerance requires a catalog and a finite half-width between zero and target mass")
        requested_mass = (target_kg-workpiece_mass_tolerance_kg, target_kg+workpiece_mass_tolerance_kg)
        if not math.isfinite(requested_mass[1]):
            raise ValueError("Nonfinite upper workpiece mass")
        if tool_com_x_tolerance_m is None:
            tool_com_x_tolerance_m = 0.
    if tool_com_x_tolerance_m is not None:
        if forearm_walls_m is None or not math.isfinite(tool_com_x_tolerance_m) or tool_com_x_tolerance_m < 0:
            raise ValueError("Tool X tolerance needs a wall catalog and a finite nonnegative half-width")
        size_tool_com_x = True
    if size_tool_mass and tcp_bending_limit is None:
        raise ValueError("Tool mass sizing requires a TCP bending limit")
    if tcp_bending_limit is not None:
        tcp = np.asarray(tcp_bending_limit, dtype=float)
        if tcp.shape != (4,) or not np.isfinite(tcp).all() or tcp[3] < 0:
            raise ValueError("TCP bending needs three finite local coordinates and a nonnegative finite limit")
    if forearm_stress_limit_pa is not None and (not math.isfinite(forearm_stress_limit_pa) or forearm_stress_limit_pa < 0):
        raise ValueError("Forearm stress limit must be finite and nonnegative")
    if any(v is not None for v in (beam_axial_stress_limit_pa,beam_axial_shear_limit_pa,beam_axial_von_mises_limit_pa)):
        beam_axial_capacity = True
    if beam_axial_capacity and beam_axial_limit_m is None:
        raise ValueError("Axial capacity requires a beam axial displacement limit")
    if tool_displacement_limit_m is not None and joint_stiffness_nm_rad is None:
        raise ValueError("Provide joint stiffnesses to size against a displacement limit")
    sections = starting_sections()
    arm = build_arm(sections)
    names = [joint.name for joint in arm.actuated_joints()]
    limits = dict(zip(names, limits_nm, strict=True))
    if waypoints is None:
        waypoints = default_waypoints()
    poses = _sample_poses(arm, waypoints, interior_samples)
    material = get_material(arm.material_id)
    density = material.density_kg_m3

    play = _pose_play(poses, elastic_play_spans, elastic_play_limit_m)

    need_tool_corners = size_tool_mass and forearm_stress_limit_pa is not None

    def evaluate(design, capacity_check=None, signed_torques=False):
        envelope = static_payload_envelope(
            design, poses, limits, density, margin=margin, target_kg=target_kg,
            tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m, payload_com_m=payload_com_m)
        record = dict(link_mass_kg=design.total_mass_kg(density), **asdict(envelope),
                      target_within_static_limits=envelope.accepts(target_kg))
        if size_tool_com_x:
            record["holding_tool_com_x_interval"] = _holding_tool_x(
                design, poses, density, limits, margin, target_kg, payload_com_m, tool_mass_kg, tool_com_m)
        for row in record["joint_requirements"]:
            row["rating_nm"] = limits[row["joint"]]
            row["required_upgrade_nm"] = max(0., -row["spare_nm"])
        if section_overrides is not None or joint_stiffness_nm_rad is not None or report_tube_torsion or root_normal_limits or report_root_corners or signed_torques or beam_axial_limit_m is not None or play or tcp_bending_limit is not None or forearm_stress_limit_pa is not None:
            record.update(beam_response(design, poses, material, target_kg, tool_mass_kg, tool_com_m,
                                        joint_stiffness_nm_rad, tube_torsion=report_tube_torsion, root_corners=report_root_corners or compare_structural_response or bool(root_normal_limits) or need_tool_corners,
                                        payload_com_m=payload_com_m, report_holding_torques=signed_torques,
                                        beam_axial_limit_m=beam_axial_limit_m))
        if tcp_bending_limit is not None:
            record["tcp_bending"] = _tcp_bending_check(record["tool_bending"]["poses"], tcp[:3], float(tcp[3]))
        if size_tool_com_x and (tcp_bending_limit is not None or forearm_stress_limit_pa is not None):
            def response_at(x):
                return beam_response(design, poses, material, target_kg, tool_mass_kg, (x,*tool_com_m[1:]),
                                     payload_com_m=payload_com_m, root_corners=forearm_stress_limit_pa is not None)
            record["structural_and_holding_tool_com_x_interval"] = structural_tool_x_interval(
                record["holding_tool_com_x_interval"], response_at(0.), response_at(1.), tool_com_m[0],
                tcp if tcp_bending_limit is not None else None, forearm_stress_limit_pa)
        if size_tool_mass:
            unloaded = record if tool_mass_kg == 0 else beam_response(
                design, poses, material, target_kg, 0., tool_com_m, payload_com_m=payload_com_m, root_corners=need_tool_corners)
            unit_tool = beam_response(design, poses, material, 0., 1., tool_com_m, include_link_weight=False, root_corners=need_tool_corners)
            record["tcp_tool_mass_interval"] = tcp_tool_mass_interval(
                unloaded["tool_bending"]["poses"], unit_tool["tool_bending"]["poses"], tcp[:3], float(tcp[3]))
            if need_tool_corners:
                record["tcp_and_forearm_tool_mass_interval"] = tcp_and_forearm_tool_mass_interval(
                    record["tcp_tool_mass_interval"], unloaded, unit_tool, forearm_stress_limit_pa)
            # The workpiece is the fixed gravity load; tool mass varies at its own center.
            holding = static_payload_envelope(design, poses, limits, density, margin=margin,
                    tool_mass_kg=target_kg, tool_com_m=payload_com_m, payload_com_m=tool_com_m)
            tcp_span = record["tcp_tool_mass_interval"]
            structure = record.get("tcp_and_forearm_tool_mass_interval")
            if structure is None:
                structure = dict(feasible=tcp_span["feasible"], minimum_kg=tcp_span["minimum_kg"], maximum_kg=tcp_span["maximum_kg"],
                                 empty_poses=tcp_span["empty_poses"], min_constraint="tcp_bending" if tcp_span["lower_poses"] else "nonnegative_mass",
                                 max_constraint="tcp_bending" if tcp_span["maximum_kg"] is not None else None,
                                 min_pose=next(iter(tcp_span["lower_poses"]),None),
                                 max_pose=next(iter(tcp_span["upper_poses"]),None))
            record["structural_and_holding_tool_mass_interval"] = intersect_tool_holding(structure, holding)
        if forearm_stress_limit_pa is not None:
            record["forearm_root_normal_stress"] = forearm_stress_check(record, forearm_stress_limit_pa)
        if play:
            model = "tool_with_joint_compliance" if joint_stiffness_nm_rad is not None else "tool_bending"
            record["elastic_backlash_budget"] = dict(elastic_model=model,
                    full_spans_rad=next(iter(play.values()))["full_spans_rad"],
                    **_elastic_play_budget(record[model], play, elastic_play_limit_m))
        if tool_displacement_limit_m is not None:
            sizing = stiffness_scale_interval(record["tool_bending"]["poses"],
                                             record["tool_with_joint_compliance"]["poses"],
                                             tool_displacement_limit_m)
            factor = sizing["min_scale"]
            sizing["stiffness_at_min_scale_nm_rad"] = (
                {name: k * factor for name, k in zip(names, joint_stiffness_nm_rad)}
                if factor is not None and factor > 0 else None)
            sizing["single_joint"] = single_joint_intervals(
                record["tool_bending"]["poses"], record["tool_with_joint_compliance"]["poses"],
                dict(zip(names, joint_stiffness_nm_rad, strict=True)), tool_displacement_limit_m)
            record["stiffness_sizing"] = sizing

            # Evaluate the rates actually supplied, even if an upgrade is feasible.
            response = record["tool_with_joint_compliance"]
            capacity_check = ("tool_with_joint_compliance", tool_displacement_limit_m)
            displacement_spare = tool_displacement_limit_m - response["peak_m"]
            overloaded = []
            for row in record["joint_requirements"]:
                row["limit_nm"] = limits[row["joint"]]
                if row["spare_nm"] < 0:
                    overloaded.append(row["joint"])
            record["design_screen"] = dict(
                passes=not overloaded and displacement_spare >= 0,
                torque_passes=not overloaded, overloaded_joints=overloaded,
                displacement_passes=displacement_spare >= 0,
                displacement_peak_m=response["peak_m"], displacement_peak_pose=response["peak_pose"],
                displacement_spare_m=displacement_spare)
        if capacity_check is not None or beam_axial_capacity:
            axial_model = "tool_with_beam_axial_strain"
            model, tolerance = capacity_check or (axial_model, beam_axial_limit_m)
            torsion = report_plate_loads or model == "tool_with_tube_torsion" or beam_axial_shear_limit_pa is not None or beam_axial_von_mises_limit_pa is not None
            corners = report_root_corners or candidate_root_stress_limit_pa is not None or beam_axial_stress_limit_pa is not None or beam_axial_von_mises_limit_pa is not None
            unloaded = record if target_kg == 0 and model in record and not corners and (not torsion or "tool_with_tube_torsion" in record) else beam_response(
                design, poses, material, 0., tool_mass_kg, tool_com_m, joint_stiffness_nm_rad, tube_torsion=torsion, root_corners=corners, payload_com_m=payload_com_m,
                beam_axial_limit_m=beam_axial_limit_m if beam_axial_capacity else None)
            unit = beam_response(design, poses, material, 1., 0., (0., 0., 0.), joint_stiffness_nm_rad,
                                 include_link_weight=False, tube_torsion=torsion, root_corners=corners, payload_com_m=payload_com_m,
                beam_axial_limit_m=beam_axial_limit_m if beam_axial_capacity else None)
            if report_root_corners:
                slopes = unit["root_corner_stresses_pa"]
                slope, pose, link, corner = max(
                    ((value, name, link, corner) for name, links in slopes.items()
                     for link, values in links.items() for corner, value in values.items()),
                    key=lambda item: abs(item[0]))
                record["root_stress_sensitivity"] = dict(signed_pa_per_kg=slope, pose=pose, link=link, corner=corner)
        if beam_axial_capacity:
            capacity = combined_payload_interval(envelope, unloaded[axial_model]["poses"],
                                                 unit[axial_model]["poses"], beam_axial_limit_m)
            if beam_axial_stress_limit_pa is not None:
                capacity = root_stress_payload_interval(capacity, unloaded["root_corner_stresses_pa"],
                        unit["root_corner_stresses_pa"], beam_axial_stress_limit_pa, **(root_normal_limits or {}))
                capacity["root_normal_allowables_pa"] = {side:min(beam_axial_stress_limit_pa,
                        (root_normal_limits or {}).get(side,beam_axial_stress_limit_pa)) for side in ("tension","compression")}
            if beam_axial_shear_limit_pa is not None:
                capacity = torsional_shear_payload_interval(capacity,unloaded["tool_with_tube_torsion"]["poses"],
                        unit["tool_with_tube_torsion"]["poses"],beam_axial_shear_limit_pa)
                capacity["torsional_shear_allowable_pa"] = beam_axial_shear_limit_pa
            if beam_axial_von_mises_limit_pa is not None:
                capacity = von_mises_payload_interval(capacity,unloaded,unit,beam_axial_von_mises_limit_pa)
                capacity["von_mises_allowable_pa"] = beam_axial_von_mises_limit_pa
            if report_plate_loads:
                record["plate_stress_cases"] = (unloaded["tool_with_tube_torsion"]["poses"],unit["tool_with_tube_torsion"]["poses"])
            if report_column_loads:
                record["column_compression_affine"] = {
                    name:{link:(-tube["root_force_n"], -unit[axial_model]["poses"][name]["tubes"][link]["root_force_n"])
                          for link,tube in point["tubes"].items()}
                    for name,point in unloaded[axial_model]["poses"].items()}
            capacity["allowable_m"] = beam_axial_limit_m
            capacity["target_within_interval"] = (capacity["feasible"] and target_kg >= capacity["min_payload_kg"]
                    and (capacity["max_payload_kg"] is None or target_kg <= capacity["max_payload_kg"]))
            for side, joint_name, pose_name in (("min",envelope.min_limiting_joint,envelope.min_limiting_pose),
                                                ("max",envelope.limiting_joint,envelope.limiting_pose)):
                if capacity.get(side+"_constraint") == "torque":
                    capacity[side+"_joint"] = joint_name
                    capacity[side+"_pose"] = pose_name
            record["beam_axial_payload_interval"] = capacity
        if capacity_check is not None:
            record["combined_payload_interval"] = combined_payload_interval(
                envelope, unloaded[model]["poses"], unit[model]["poses"], tolerance)
            if candidate_root_stress_limit_pa is not None:
                record["root_stress_combined_interval"] = root_stress_payload_interval(
                    record["combined_payload_interval"], unloaded["root_corner_stresses_pa"],
                    unit["root_corner_stresses_pa"], candidate_root_stress_limit_pa, **(root_normal_limits or {}))
            if candidate_play_capacity is not None:
                play_bounds, shared_limit = candidate_play_capacity
                span = combined_payload_interval(envelope, unloaded[model]["poses"], unit[model]["poses"], tolerance,
                                                 play_bounds_m=play_bounds, shared_limit_m=shared_limit)
                span = root_stress_payload_interval(span, unloaded["root_corner_stresses_pa"],
                        unit["root_corner_stresses_pa"], candidate_root_stress_limit_pa, **(root_normal_limits or {}))
                for side,joint,pose in (("min",envelope.min_limiting_joint,envelope.min_limiting_pose),
                                        ("max",envelope.limiting_joint,envelope.limiting_pose)):
                    if span.get(side+"_constraint") == "torque":
                        span[side+"_joint"], span[side+"_pose"] = joint, pose
                    if span["feasible"] and span[side+"_constraint"] == "elastic_backlash":
                        name = span[side+"_pose"]
                        mass = span[side+"_payload_kg"]
                        bias = unloaded[model]["poses"][name]["total_world_m"]
                        slope = unit[model]["poses"][name]["total_world_m"]
                        elastic = math.hypot(*(b + mass * j for b, j in zip(bias, slope)))
                        play_bound = play_bounds[name]
                        span[side+"_elastic_play"] = dict(elastic_m=elastic, backlash_bound_m=play_bound,
                                combined_bound_m=elastic + play_bound, shared_limit_m=shared_limit)
                record["elastic_play_payload_interval"] = span
        return record

    analysis = "static gravity at two poses" if len(poses) == 2 else "static gravity at sampled poses"
    report = dict(model=arm.name, analysis=analysis, interior_samples=interior_samples,
                  sample_count=len(poses), tool_mass_kg=tool_mass_kg, tool_com_m=list(tool_com_m), payload_com_m=list(payload_com_m),
                  margin=margin, limits_nm=limits, poses_rad=poses)
    if joint_stiffness_nm_rad is not None:
        report["joint_stiffness_nm_rad"] = dict(zip(names, joint_stiffness_nm_rad, strict=True))
    if tool_displacement_limit_m is not None:
        report["tool_displacement_limit_m"] = tool_displacement_limit_m
    if compare_structural_response and not section_overrides:
        raise ValueError("Paired structural comparison requires a section replacement")
    deviations = _wall_deviations(forearm_walls_m if forearm_walls_m is not None else (), forearm_wall_deviations_m)
    if min_forearm_gap_m is not None and (not math.isfinite(min_forearm_gap_m) or min_forearm_gap_m < 0):
        raise ValueError("Forearm gap must be finite and nonnegative")
    required_gaps = {} if min_forearm_gap_m is None else dict.fromkeys(poses, min_forearm_gap_m)
    seen = set()
    for name, raw_gap in pose_forearm_gaps or ():
        gap = float(raw_gap)
        if name not in poses or name in seen or not math.isfinite(gap) or gap < 0:
            raise ValueError("Pose gap requires a distinct sampled pose and a finite nonnegative distance")
        seen.add(name)
        required_gaps[name] = max(required_gaps.get(name,0.), gap)
    if (check_selected_clearance or required_gaps or export_selected_directory is not None) and forearm_walls_m is None:
        raise ValueError("Selected clearance or export needs a forearm wall catalog")
    if forearm_profiles_m is not None and forearm_walls_m is None:
        raise ValueError("Profile selection requires a forearm wall catalog")
    if forearm_walls_m is not None:
        if tcp_bending_limit is None or forearm_stress_limit_pa is None:
            raise ValueError("Static gauge selection needs both TCP bending and forearm stress limits")
        if not len(forearm_walls_m) or len(set(forearm_walls_m)) != len(forearm_walls_m):
            raise ValueError("Expected a nonempty list of distinct actual forearm wall thicknesses")
        if section_overrides is not None:
            _section_changes(sections, section_overrides)
        stock = sections | (section_overrides or {})
        template = stock["forearm"]
        profiles = [(template.outer_height_m,template.outer_width_m)] if forearm_profiles_m is None else forearm_profiles_m
        if not profiles or any(len(pair) != 2 for pair in profiles) or len({tuple(pair) for pair in profiles}) != len(profiles):
            raise ValueError("Expected distinct forearm profiles as outer height and width pairs")

        @lru_cache(maxsize=None)
        def stock_gaps(height, width, wall):
            from .wall_export import sampled_stock_gaps
            section = Section(height,width,wall)
            return sampled_stock_gaps(build_arm(stock | {"forearm":section}), poses, density)

        @lru_cache(maxsize=None)
        def assess_wall(height, width, wall):
            section = Section(height, width, wall)
            _section_changes(sections, {"forearm":section})
            design = build_arm(stock | {"forearm":section})
            result = evaluate(design)
            holding_failures = [row for row in result["joint_requirements"] if row["spare_nm"] < 0]
            tcp_check, stress_check = result["tcp_bending"], result["forearm_root_normal_stress"]
            row = dict(outer_height_m=height, outer_width_m=width, wall_m=wall, forearm_mass_kg=design.link("forearm").mass_kg(density),
                                holding_failures=holding_failures, holding_requirements=result["joint_requirements"], tcp_bending=tcp_check, forearm_root_normal_stress=stress_check,
                                eligible=not holding_failures and tcp_check["passes"] and stress_check["passes"])

            if size_tool_com_x:
                row["structural_and_holding_tool_com_x_interval"] = result["structural_and_holding_tool_com_x_interval"]
            if required_gaps:
                row["static_checks_pass"] = row["eligible"]
                if row["eligible"]:
                    row["forearm_clearance"] = _forearm_gap_check(stock_gaps(height,width,wall)["poses"], required_gaps)
                    row["eligible"] = row["forearm_clearance"]["passes"]
            return row

        def record_holding_peaks(ratings, requirements, location):
            for req in requirements:
                if req.joint not in ratings or req.required_nm > ratings[req.joint]["required_nm"]:
                    ratings[req.joint] = dict(required_nm=req.required_nm, signed_holding_nm=req.signed_holding_nm,
                            rating_nm=limits[req.joint], deficit_nm=max(0.,-req.spare_nm), spare_nm=req.spare_nm,
                            **location, pose=req.limiting_pose)

        @lru_cache(maxsize=None)
        def workpiece_at(height, width, wall, x):
            design = build_arm(stock | {"forearm":Section(height,width,wall)})
            def holding_at(mass):
                return static_payload_envelope(design,poses,limits,density,margin=margin,target_kg=mass,
                    tool_mass_kg=tool_mass_kg,tool_com_m=(x,*tool_com_m[1:]),payload_com_m=payload_com_m)

            holding = holding_at(target_kg)
            mass_ratings = {}
            if workpiece_mass_tolerance_kg is not None:
                for mass in sorted(set(requested_mass)):
                    mass_ratings[mass] = (holding if mass == target_kg else holding_at(mass)).joint_requirements

            baseline = beam_response(design,poses,material,0.,tool_mass_kg,(x,*tool_com_m[1:]),root_corners=True)
            unit = beam_response(design,poses,material,1.,0.,(0.,0.,0.),payload_com_m=payload_com_m,
                                 root_corners=True,include_link_weight=False)
            tcp_span = tcp_tool_mass_interval(baseline["tool_bending"]["poses"],unit["tool_bending"]["poses"],tcp[:3],float(tcp[3]))
            structure = tcp_and_forearm_tool_mass_interval(tcp_span,baseline,unit,forearm_stress_limit_pa)
            peaks = (workpiece_structural_peaks(baseline,unit,requested_mass,tcp,forearm_stress_limit_pa)
                     if workpiece_mass_tolerance_kg is not None else {})
            return holding, intersect_tool_holding(structure,holding), peaks, mass_ratings

        options = [_assess_wall_endpoints(partial(assess_wall,height,width),wall,deviations)
                   for height,width in profiles for wall in sorted(forearm_walls_m)]
        lightest = min(row["forearm_mass_kg"] for row in options)
        for row in options:
            if size_tool_com_x:
                row["common_tool_com_x_interval"] = _common_tool_x(row)
            if tool_com_x_tolerance_m is not None:
                common = row["common_tool_com_x_interval"]
                lo,hi = tool_com_m[0]-tool_com_x_tolerance_m, tool_com_m[0]+tool_com_x_tolerance_m
                if not math.isfinite(lo) or not math.isfinite(hi):
                    raise ValueError("Nonfinite requested tool X range")
                low_deficit = high_deficit = None
                if common["feasible"]:
                    a,b = common["minimum_x_m"],common["maximum_x_m"]
                    low_deficit = 0. if a is None else max(0.,a-lo)
                    high_deficit = 0. if b is None else max(0.,hi-b)
                passes = low_deficit == 0. and high_deficit == 0.
                row["tool_com_x_tolerance"] = dict(requested_min_m=lo, requested_max_m=hi, passes=passes,
                        lower_shortfall_m=low_deficit, upper_shortfall_m=high_deficit,
                        fixed_x_checks_pass=row["eligible"])
                joint_ratings = {}
                range_ratings = {}
                worst_structure = {}
                workpiece_cases, combined_cases = [], []
                for label,case in {"nominal":row, **row.get("endpoints",{})}.items():
                    for x in sorted({lo,hi}):
                        envelope, combined, peaks, mass_ratings = workpiece_at(row["outer_height_m"],row["outer_width_m"],case["wall_m"],x)
                        location = dict(stock=label,wall_m=case["wall_m"],tool_x_m=x)
                        for metric, load in peaks.items():
                            field = "peak_m" if metric == "tcp_bending" else "peak_pa"
                            if metric not in worst_structure or load[field] > worst_structure[metric][field]:
                                worst_structure[metric] = dict(**location, **load)
                        workpiece_cases.append((location,envelope))
                        combined_cases.append((location,combined))
                        record_holding_peaks(joint_ratings,envelope.joint_requirements,location)
                        for mass, requirements in mass_ratings.items():
                            record_holding_peaks(range_ratings,requirements,dict(**location,workpiece_kg=mass,margin=margin))
                row["tool_com_x_tolerance"]["holding_ratings"] = joint_ratings
                row["tool_com_x_tolerance"]["workpiece_holding_interval"] = _common_workpiece_holding(workpiece_cases,target_kg)
                row["tool_com_x_tolerance"]["workpiece_static_interval"] = _common_workpiece_structure(combined_cases,target_kg)
                row["eligible"] = row["eligible"] and passes
                if workpiece_mass_tolerance_kg is not None:
                    capacity = row["tool_com_x_tolerance"]["workpiece_static_interval"]
                    lower, upper = requested_mass
                    low_deficit = high_deficit = None
                    if capacity["feasible"]:
                        low_deficit = max(0.,capacity["minimum_kg"]-lower)
                        ceiling = capacity["maximum_kg"]
                        high_deficit = 0. if ceiling is None else max(0.,upper-ceiling)
                    covered = low_deficit == 0. and high_deficit == 0.
                    row["workpiece_mass_tolerance"] = dict(minimum_kg=lower, maximum_kg=upper, passes=covered,
                            lower_shortfall_kg=low_deficit, upper_shortfall_kg=high_deficit, worst_structure=worst_structure,
                            holding_ratings=range_ratings)
                    row["eligible"] = row["eligible"] and covered
            row["extra_mass_vs_lightest_catalog_kg"] = row["forearm_mass_kg"] - lightest
        chosen = min((row for row in options if row["eligible"]), key=lambda row:row["forearm_mass_kg"], default=None)
        selection = dict(selected=chosen, options=options)
        report["static_forearm_gauge_selection"] = selection
        if check_selected_clearance:
            if chosen is None:
                selection["stock_clearance"] = dict(status="no_eligible_profile")
            else:
                clearance = dict(status="evaluated", nominal_wall_m=chosen["wall_m"])
                for label,h,w in (("selected",chosen["outer_height_m"],chosen["outer_width_m"]),
                                  ("reference",template.outer_height_m,template.outer_width_m)):
                    clearance[label] = dict(outer_height_m=h, outer_width_m=w, **stock_gaps(h,w,chosen["wall_m"]))
                selection["stock_clearance"] = clearance
        if export_selected_directory is not None:
            from .wall_export import export_selected
            if chosen is None:
                raise ValueError("No eligible static forearm profile for export")
            section = Section(chosen["outer_height_m"], chosen["outer_width_m"], chosen["wall_m"])
            nominal = stock | {"forearm":section}
            evidence = dict(gauge=chosen, poses_rad=poses, payload_kg=target_kg, payload_com_m=list(payload_com_m),
                            tool_mass_kg=tool_mass_kg, tool_com_m=list(tool_com_m), output_limits_nm=limits,
                            holding_margin=margin, forearm_gap_requirements_m=required_gaps)
            record = dict(passes=True, upper_wall_m=nominal["upper_arm"].wall_thickness_m, forearm_wall_m=chosen["wall_m"],
                          arm_link_mass_kg=build_arm(nominal).total_mass_kg(density), static_gauge_qualification=evidence)
            export_selected(record, export_selected_directory, nominal_sections=nominal)
            selection["export_directory"] = str(export_selected_directory)
    if section_overrides is None:
        return {**report, **evaluate(arm, candidate_capacity_check, report_holding_torques)}

    changes = _section_changes(sections, section_overrides)
    candidate_arm = build_arm(sections | section_overrides)
    baseline = evaluate(arm)
    candidate = evaluate(candidate_arm, candidate_capacity_check, report_holding_torques)
    before, after = baseline["max_payload_kg"], candidate["max_payload_kg"]
    required = {row["joint"]: row["required_nm"] for row in baseline["joint_requirements"]}
    if compare_structural_response:
        report["paired_structural_response"] = dict(payload_kg=target_kg, **_paired_structure(baseline, candidate))
    return dict(**report, sections=changes, baseline=baseline, candidate=candidate,
                delta_link_mass_kg=candidate["link_mass_kg"] - baseline["link_mass_kg"],
                delta_max_payload_kg=None if before is None or after is None else after - before,
                delta_required_nm={row["joint"]: row["required_nm"] - required[row["joint"]]
                                   for row in candidate["joint_requirements"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True,
                        help="Joint output limits in order from J1 to J6")
    parser.add_argument("--target-kg", type=float, default=SPEC.payload_kg,
                        help="Additional payload mass in kg")
    parser.add_argument("--tool-mass-kg", type=float, default=0.0,
                        help="Fixed tool mass in kg")
    parser.add_argument("--payload-com-m", nargs=3, type=float, default=(0.,0.,0.),
                        metavar=("X","Y","Z"), help="Payload center in metres relative to the rigid tool frame")
    parser.add_argument("--tool-com-m", nargs=3, type=float, default=(0., 0., 0.),
                        metavar=("X", "Y", "Z"), help="Tool-local centre of mass in metres")
    parser.add_argument("--margin", type=float, default=SPEC.torque_margin)
    parser.add_argument("--waypoints", type=Path, help="JSON object of named J1–J6 angles in radians")
    parser.add_argument("--interior-samples", type=int, default=0,
                        help="Equally spaced interior poses per joint-space segment")
    parser.add_argument("--compare-structural-response", action="store_true",
                        help="Compare root stress at matching corners and tool bending at matching poses")
    parser.add_argument("--compare-section", nargs=4, action="append",
                        metavar=("LINK", "HEIGHT_M", "WIDTH_M", "WALL_M"),
                        help="Replace one hollow section in the candidate, repeat for other links")
    parser.add_argument("--joint-stiffness-nm-rad", nargs=6, type=float, metavar="K",
                        help="Positive output torsional stiffness in N m/rad for J1 through J6")
    parser.add_argument("--tool-displacement-limit-m", type=float,
                        help="Size the six stiffnesses together and each joint individually across sampled poses")
    parser.add_argument("--elastic-play-span", nargs=2, action="append", metavar=("JOINT","FULL_SPAN_RAD"),
                        help="Centered gearbox full output backlash for the elastic tool-origin budget")
    parser.add_argument("--elastic-play-limit-m", type=float,
                        help="Common tool-origin position allowance for gravity deflection and joint play")
    parser.add_argument("--beam-axial-limit-m", type=float, help="Check tool origin displacement from tube bending and axial strain")
    parser.add_argument("--beam-axial-capacity", action="store_true", help="Intersect sampled joint torque and axial-plus-bending displacement limits over added payload mass")
    parser.add_argument("--beam-axial-stress-limit-pa", type=float, help="Include the symmetric root normal stress limit in the axial displacement payload interval")
    parser.add_argument("--beam-axial-shear-limit-pa", type=float, help="Include signed closed-tube torsional shear in the axial displacement payload interval")
    parser.add_argument("--beam-axial-von-mises-limit-pa", type=float, help="Include co-located normal stress and torsional shear as a von Mises limit throughout the payload interval")
    parser.add_argument("--forearm-wall-deviation-m", nargs=3, type=float, action="append",
                        metavar=("NOMINAL","MIN_DELTA","MAX_DELTA"), help="Screen the two signed offsets as well as the nominal gauge")
    parser.add_argument("--pose-forearm-gap", nargs=2, action="append", metavar=("POSE","GAP_M"),
                        help="Require this forearm gap at one sampled pose; a larger global minimum takes precedence")
    parser.add_argument("--min-forearm-gap-m", type=float,
                        help="Require sampled nonadjacent forearm stock separation and at least this gap for selection")
    parser.add_argument("--export-selected", help="Publish the eligible nominal static design and its qualification to a new STEP/URDF directory")
    parser.add_argument("--check-selected-clearance", action="store_true",
                        help="Compare selected and reference nonadjacent stock gaps at sampled poses and selected nominal wall")
    parser.add_argument("--forearm-profile-m", nargs=2, type=float, action="append", metavar=("HEIGHT_M","WIDTH_M"),
                        help="Candidate outer dimensions for every listed forearm wall, repeat per profile")
    parser.add_argument("--forearm-walls-m", type=float, nargs="+", help="Select the lightest actual wall meeting holding, TCP bending and forearm stress limits")
    parser.add_argument("--workpiece-mass-tolerance-kg", type=float, help="Require the full ± mass half-width around the target across specified stock and tool X cases")
    parser.add_argument("--tool-com-x-tolerance-m", type=float, help="Require the full interval ± this half-width about the specified tool center X for each catalog stock case")
    parser.add_argument("--size-tool-com-x", action="store_true", help="Find the holding-only signed tool-local X center interval with Y/Z and both masses fixed")
    parser.add_argument("--size-tool-mass", action="store_true",
                        help="Find tool masses meeting only the static TCP bending limit at the specified tool CoM")
    parser.add_argument("--tcp-bending-limit", type=float, nargs=4, metavar=("X_M","Y_M","Z_M","LIMIT_M"),
                        help="Allowable static bending displacement at a rigid tool-local working point")
    parser.add_argument("--forearm-stress-limit-pa", type=float, help="Allowable forearm root normal stress under static gravity")
    args = parser.parse_args()
    try:
        waypoints = load_waypoints(args.waypoints) if args.waypoints else None
        result = screen(args.limits_nm, args.target_kg, args.margin,
                        waypoints=waypoints, interior_samples=args.interior_samples,
                        tcp_bending_limit=args.tcp_bending_limit, forearm_stress_limit_pa=args.forearm_stress_limit_pa, size_tool_mass=args.size_tool_mass, size_tool_com_x=args.size_tool_com_x, tool_com_x_tolerance_m=args.tool_com_x_tolerance_m, workpiece_mass_tolerance_kg=args.workpiece_mass_tolerance_kg, forearm_walls_m=args.forearm_walls_m, forearm_profiles_m=args.forearm_profile_m, check_selected_clearance=args.check_selected_clearance, min_forearm_gap_m=args.min_forearm_gap_m, pose_forearm_gaps=args.pose_forearm_gap, export_selected_directory=args.export_selected, forearm_wall_deviations_m=args.forearm_wall_deviation_m,
                        elastic_play_spans=args.elastic_play_span, elastic_play_limit_m=args.elastic_play_limit_m,
                        section_overrides=_parse_sections(args.compare_section), compare_structural_response=args.compare_structural_response,
                        joint_stiffness_nm_rad=args.joint_stiffness_nm_rad,
                        tool_displacement_limit_m=args.tool_displacement_limit_m, beam_axial_limit_m=args.beam_axial_limit_m,
                        beam_axial_capacity=args.beam_axial_capacity, beam_axial_stress_limit_pa=args.beam_axial_stress_limit_pa,
                        beam_axial_shear_limit_pa=args.beam_axial_shear_limit_pa, beam_axial_von_mises_limit_pa=args.beam_axial_von_mises_limit_pa,
                        tool_mass_kg=args.tool_mass_kg, tool_com_m=args.tool_com_m, payload_com_m=args.payload_com_m)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        parser.error(str(exc))
