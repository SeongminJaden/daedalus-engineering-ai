"""Hand off the nominal tube stock and arm inertias from a wall selection."""
import argparse
from dataclasses import asdict, replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import numpy as np

from core.assembly.kinematics import forward_kinematics
from core.assembly.urdf import UNMODELLED_LIMIT, assembly_to_urdf
from core.materials import get_material
from geometry.cad_export.assembly import export_assembly_step
from geometry.cad_export.hollow_rect import export_step, import_step
from geometry.cad_export.kernel import require_kernel
from physics.dynamics.inertia import hollow_rect_inertia, link_inertia
from .arm import Section, build_arm, joint_segment_samples, starting_sections
from .stock_clearance import StockClearanceRejected, assess_clearance, stock_clearance


def _mass_properties(shape, density):
    """Convert OpenCascade integrals in mm to mass, center and centroidal inertia in SI."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    mass = props.Mass() * density * 1e-9
    center = np.asarray(props.CentreOfMass().Coord()) * 1e-3
    tensor = props.MatrixOfInertia()
    inertia = np.array([[tensor.Value(r+1, c+1) for c in range(3)] for r in range(3)]) * density * 1e-15
    return mass, center, inertia


def _check_mass_properties(step, inertial, density, kernel):
    part = import_step(step, kernel)
    shape = part.wrapped if kernel.name == "build123d" else part.val().wrapped
    mass, center, inertia = _mass_properties(shape, density)
    axes = "xyz"
    moments = {f"i{axes[r]}{axes[c]}": inertia[r, c]
               for r in range(3) for c in range(r, 3)}
    if inertial is None or any(inertial.find(tag) is None for tag in ("origin","mass","inertia")):
        raise ValueError(f"{step.name} has an incomplete URDF inertial entry")
    origin = inertial.find("origin")
    if [float(v) for v in origin.get("rpy", "0 0 0").split()] != [0., 0., 0.]:
        raise ValueError("Expected URDF inertia axes aligned with the link frame")
    if not math.isclose(mass, float(inertial.find("mass").get("value")), rel_tol=1e-8):
        raise ValueError(f"{step.name} mass differs from the URDF")
    urdf_center = list(map(float, origin.get("xyz", "0 0 0").split()))
    if len(urdf_center) != 3 or not np.allclose(center, urdf_center, rtol=0, atol=1e-9):
        raise ValueError(f"{step.name} center of mass differs from the URDF")
    for label, moment in moments.items():
        if not math.isclose(moment, float(inertial.find("inertia").get(label)), rel_tol=1e-8, abs_tol=1e-12):
            raise ValueError(f"{step.name} centroidal {label} differs from the URDF")
    return dict(mass_kg=mass, center_of_mass_link_m=center.tolist(), centroidal_inertia_kg_m2=moments)


def _check_tube_dimensions(name, part, density, measured):
    length, width, height, wall = (part[key] for key in ("length_m", "outer_width_m", "outer_height_m", "wall_m"))
    if not all(math.isfinite(v) and v > 0 for v in (length,width,height,wall,density)) or 2*wall >= min(width,height):
        raise ValueError(f"{name} has invalid hollow stock dimensions or density")
    expected_mass = density * length * 2*wall*(width+height-2*wall)
    if not math.isclose(expected_mass, measured["mass_kg"], rel_tol=1e-8):
        raise ValueError(f"{name} measured mass differs from the specified hollow stock")
    if not np.allclose(measured["center_of_mass_link_m"], [length/2,0.,0.], rtol=0., atol=1e-9):
        raise ValueError(f"{name} measured mass center differs from the specified hollow stock")
    tensor = hollow_rect_inertia(length, width, height, wall, density)
    for i, j in zip(*np.triu_indices(3)):
        field = "i" + "xyz"[i] + "xyz"[j]
        if not math.isclose(measured["centroidal_inertia_kg_m2"][field], tensor[i,j], rel_tol=1e-8, abs_tol=1e-12):
            raise ValueError(f"{name} measured {field} differs from the specified hollow stock")


def _check_tool_kinematics(urdf, arm, poses):
    """Compare the exported serial chain against the design's tool frame."""
    from scipy.spatial.transform import Rotation

    def vector(node, attribute):
        if node is None or attribute not in node.attrib:
            raise ValueError(f"Missing URDF {attribute} vector")
        values = np.asarray([float(v) for v in node.get(attribute).split()])
        if values.shape != (3,) or not np.isfinite(values).all():
            raise ValueError(f"Invalid URDF {attribute} vector")
        return values

    chain = []
    travel = {}
    parent = "base"
    joints = list(arm.ordered_joints())
    for name, child, kind in [(j.name,j.child,"revolute") for j in joints] + [("tool_fixed","tool","fixed")]:
        entries = urdf.findall(f"./joint[@name='{name}']")
        if len(entries) != 1:
            raise ValueError(f"Expected one URDF joint {name}")
        joint = entries[0]
        if (joint.get("type") != kind or joint.find("parent") is None or joint.find("child") is None or
                joint.find("parent").get("link") != parent or joint.find("child").get("link") != child):
            raise ValueError(f"URDF chain differs at {name}")
        if kind == "revolute":
            limits = joint.findall("limit")
            if len(limits) != 1:
                raise ValueError(f"Expected one URDF limit element at {name}")
            design_joint = joints[len(chain)]
            expected = dict(lower=design_joint.lower_limit, upper=design_joint.upper_limit,
                            effort=UNMODELLED_LIMIT, velocity=UNMODELLED_LIMIT)
            for attribute, target in expected.items():
                try:
                    value = float(limits[0].get(attribute, ""))
                except ValueError as exc:
                    raise ValueError(f"Missing or invalid URDF limit {attribute} at {name}") from exc
                if value != target:
                    raise ValueError(f"URDF limit {attribute} differs at {name}: {value} vs {target}")
            travel[name] = dict(lower_rad=expected["lower"], upper_rad=expected["upper"])
        origin = joint.find("origin")
        rotation = Rotation.from_euler("xyz", vector(origin, "rpy"))
        axis = None if kind == "fixed" else vector(joint.find("axis"), "xyz")
        if axis is not None and not math.isclose(float(np.linalg.norm(axis)), 1., abs_tol=1e-12):
            raise ValueError(f"Invalid URDF rotation axis at {name}")
        chain.append((vector(origin, "xyz"), rotation, axis))
        parent = child
    if not poses:
        raise ValueError("Expected qualification poses for URDF tool audit")
    errors = {}
    for name, q in poses.items():
        if len(q) != arm.dof or not np.isfinite(q).all() or not arm.within_limits(q, tol=0):
            raise ValueError(f"Invalid qualification angles at {name}")
        position, orientation = np.zeros(3), Rotation.identity()
        for i,(offset, rotation, axis) in enumerate(chain):
            position += orientation.apply(offset)
            orientation = orientation * rotation
            if axis is not None:
                orientation = orientation * Rotation.from_rotvec(axis*q[i])
        reference = forward_kinematics(arm, q).tool
        errors[name] = (float(np.linalg.norm(position-reference[:3,3])),
                        float((orientation.inv()*Rotation.from_matrix(reference[:3,:3])).magnitude()))
    pos_pose = max(errors, key=lambda name:errors[name][0])
    rot_pose = max(errors, key=lambda name:errors[name][1])
    peak_m, peak_rad = errors[pos_pose][0], errors[rot_pose][1]
    if peak_m > 1e-9 or peak_rad > 1e-9:
        raise ValueError(f"URDF tool kinematics mismatch: {peak_m:g} m at {pos_pose}, {peak_rad:g} rad at {rot_pose}")
    return dict(pose_count=len(poses), max_position_error_m=peak_m, position_witness=pos_pose,
                max_orientation_error_rad=peak_rad, orientation_witness=rot_pose, joint_travel_rad=travel,
                urdf_effort_velocity=dict(role="unmodelled_placeholder", effort_nm=UNMODELLED_LIMIT,
                                          velocity_rad_s=UNMODELLED_LIMIT))


def audit_stock_inertia(directory):
    """Re-read both tube STEP files and URDF, checking the declared nominal stock."""
    bundle = Path(directory)
    manifest = json.loads((bundle / "manifest.json").read_text())
    if manifest["urdf"] != "arm.urdf":
        raise ValueError("Expected arm.urdf in the selected-stock bundle")
    urdf = ET.parse(bundle / "arm.urdf")
    density = manifest["density_kg_m3"]
    kernel = require_kernel()
    qualifications = [manifest["paired_structural_qualification"]] if "paired_structural_qualification" in manifest else []
    qualifications.extend(case["paired_structural_qualification"] for case in
                          manifest.get("payload_scenario_qualification", {}).get("cases", {}).values()
                          if "paired_structural_qualification" in case)
    verified = {}
    for name in ("upper_arm", "forearm"):
        part = manifest["parts"][name]
        gauge = "upper_wall_m" if name == "upper_arm" else "forearm_wall_m"
        if any(q["nominal_stock"][gauge] != part["wall_m"] for q in qualifications):
            raise ValueError(f"{name} wall differs from its paired structural qualification")
        if part["file"] != name + ".step":
            raise ValueError(f"Expected {name}.step in the selected-stock bundle")
        inertials = urdf.findall(f"./link[@name='{name}']/inertial")
        if len(inertials) != 1:
            raise ValueError(f"Expected one URDF inertial entry for {name}")
        measured = _check_mass_properties(bundle / part["file"], inertials[0], density, kernel)
        _check_tube_dimensions(name, part, density, measured)
        verified[name] = dict(wall_m=part["wall_m"], **measured)
    report = dict(parts=verified, density_kg_m3=density)
    for key in ("motion_gauge_qualification","static_gauge_qualification"):
        if key not in manifest:
            continue
        selected = manifest[key]["gauge"]
        forearm = verified["forearm"]
        if (not selected["eligible"] or selected["wall_m"] != forearm["wall_m"]
                or not math.isclose(selected["forearm_mass_kg"], forearm["mass_kg"], rel_tol=1e-8)):
            raise ValueError("Selected forearm gauge differs from the audited stock")
        if key == "static_gauge_qualification":
            part = manifest["parts"]["forearm"]
            if any(selected[field] != part[field] for field in ("outer_width_m","outer_height_m")):
                raise ValueError("Selected static profile differs from the audited stock dimensions")
            if any(not row["eligible"] for row in selected.get("endpoints",{}).values()):
                raise ValueError("Selected static profile contains a failed wall endpoint")
        sections = {name:Section(**dims) for name,dims in manifest["nominal_sections_m"].items()}
        report["tool_kinematics"] = _check_tool_kinematics(
            urdf, build_arm(sections), manifest[key]["poses_rad"])
    return report


def replay_static_nominal(directory, *, include_endpoints=False):
    """Reanalyse the stored nominal stock and compare the recorded gravity checks."""
    manifest = json.loads((Path(directory)/"manifest.json").read_text())
    if "static_gauge_qualification" not in manifest:
        raise ValueError("Nominal static replay needs a static gauge qualification")
    evidence = manifest["static_gauge_qualification"]
    gauge = evidence["gauge"]
    sections = {name:Section(**dims) for name,dims in manifest["nominal_sections_m"].items()}
    if set(sections) != set(starting_sections()):
        raise ValueError("Incomplete nominal stock for static replay")
    nominal = _replay_gravity_case(manifest, evidence, gauge, sections)
    if not include_endpoints:
        return nominal
    endpoints = gauge.get("endpoints",{})
    offsets = gauge.get("signed_deviations_m",[])
    if not endpoints and not offsets:
        return dict(nominal, endpoints={})
    if (set(endpoints) != {"minimum","maximum"} or len(offsets) != 2 or
            not all(math.isfinite(v) for v in offsets) or offsets[0] > offsets[1]):
        raise ValueError("Incomplete or inconsistent static wall endpoint specification")
    nominal["endpoints"] = {}
    for name,offset in zip(("minimum","maximum"),offsets):
        saved = endpoints[name]
        actual = replace(sections["forearm"], wall_thickness_m=sections["forearm"].wall_thickness_m + offset)
        if (saved["wall_m"] != actual.wall_thickness_m or saved["outer_width_m"] != actual.outer_width_m or
                saved["outer_height_m"] != actual.outer_height_m or not saved["eligible"]):
            raise ValueError(f"Static replay {name} endpoint identity differs from the specified wall")
        if (saved["tcp_bending"]["tcp_local_m"] != gauge["tcp_bending"]["tcp_local_m"] or
                saved["tcp_bending"]["limit_m"] != gauge["tcp_bending"]["limit_m"] or
                saved["forearm_root_normal_stress"]["limit_pa"] != gauge["forearm_root_normal_stress"]["limit_pa"]):
            raise ValueError(f"Static replay {name} endpoint uses a different structural requirement")
        try:
            result = _replay_gravity_case(manifest,evidence,saved,sections | {"forearm":actual})
        except ValueError as exc:
            raise ValueError(f"{name} endpoint: {exc}") from exc
        nominal["endpoints"][name] = dict(wall_m=actual.wall_thickness_m, **result)
    return nominal


def _replay_gravity_case(manifest, evidence, gauge, sections):
    from .payload import screen
    arm = build_arm(sections)
    section = sections["forearm"]
    if (gauge["outer_width_m"] != section.outer_width_m or gauge["outer_height_m"] != section.outer_height_m
            or gauge["wall_m"] != section.wall_thickness_m or not math.isclose(
                gauge["forearm_mass_kg"], arm.link("forearm").mass_kg(get_material(arm.material_id).density_kg_m3), rel_tol=1e-10)):
        raise ValueError("Static replay nominal or endpoint stock dimensions or mass differ")
    if arm.material_id != manifest["material"]:
        raise ValueError("Nominal static replay material differs from manifest")
    names = [joint.name for joint in arm.actuated_joints()]
    ratings = evidence["output_limits_nm"]
    if set(ratings) != set(names):
        raise ValueError("Static replay needs six named output ratings")
    tcp = gauge["tcp_bending"]
    stress = gauge["forearm_root_normal_stress"]
    computed = screen([ratings[name] for name in names], evidence["payload_kg"], evidence["holding_margin"],
                      tool_mass_kg=evidence["tool_mass_kg"], tool_com_m=evidence["tool_com_m"],
                      payload_com_m=evidence["payload_com_m"], waypoints=evidence["poses_rad"],
                      section_overrides=sections, tcp_bending_limit=[*tcp["tcp_local_m"],tcp["limit_m"]],
                      forearm_stress_limit_pa=stress["limit_pa"])["candidate"]

    def compare(label, actual, stored, fields, absolute_tolerance):
        for field in fields:
            value = stored[field]
            if type(value) not in (int,float) or not math.isclose(actual[field],value,rel_tol=1e-10,abs_tol=absolute_tolerance):
                raise ValueError(f"Static replay differs at {label}.{field}")

    for key, saved, fields, tol in (
            ("tcp_bending",tcp,("peak_m","headroom_m"),1e-12),
            ("forearm_root_normal_stress",stress,("peak_pa","headroom_pa"),1e-5)):
        check = computed[key]
        compare(key,check,saved,fields,tol)
        if saved["pose"] != check["pose"] or saved["passes"] is not check["passes"] or not check["passes"]:
            raise ValueError(f"Static replay pose or qualification differs at {key}")
    for field in ("origin_tool_m","rotation_contribution_tool_m","total_tool_m"):
        saved_vector = np.asarray(tcp["witness"][field], dtype=float)
        if saved_vector.shape != (3,) or not np.allclose(computed["tcp_bending"]["witness"][field], saved_vector,
                                                         rtol=1e-10, atol=1e-12):
            raise ValueError(f"Static replay differs at tcp_bending.witness.{field}")
    rows = {row["joint"]:row for row in gauge["holding_requirements"]}
    if len(gauge["holding_requirements"]) != len(names) or set(rows) != set(names):
        raise ValueError("Static replay found missing or duplicate holding joints")
    for actual in computed["joint_requirements"]:
        name = actual["joint"]
        stored = rows[name]
        compare(name,actual,stored,("required_nm","signed_holding_nm","spare_nm","rating_nm","required_upgrade_nm"),1e-9)
        if actual["limiting_pose"] != stored["limiting_pose"] or actual["spare_nm"] < 0:
            raise ValueError(f"Static replay holding pose or qualification differs at {name}")
    return dict(pose_count=len(evidence["poses_rad"]), tcp_bending=computed["tcp_bending"],
                forearm_root_normal_stress=computed["forearm_root_normal_stress"], holding_requirements=computed["joint_requirements"])


def _posed_step(bundle, arm, q, density, kernel):
    path = bundle / "posed_arm.step"
    export_assembly_step(arm, q, density, path, kernel=kernel)
    imported = import_step(path, kernel)
    solids = imported.solids() if kernel.name == "build123d" else imported.solids().vals()
    if len(solids) != len(arm.links):
        raise ValueError("Posed STEP solid count differs from the assembly")
    measured = [(s.wrapped, *_mass_properties(s.wrapped, density)) for s in solids]
    shapes = {}
    pose = forward_kinematics(arm, q)
    centers = {}
    for link in arm.links:
        transform = pose.link_transforms[link.name]
        rotation = transform[:3, :3]
        center = transform[:3, 3] + rotation @ link.com_local()
        inertia = rotation @ link_inertia(link, density) @ rotation.T
        # STEP readers may reorder solids. Match by mass, placement and tensor.
        for i, (shape, mass, observed, tensor) in enumerate(measured):
            if (math.isclose(mass, link.mass_kg(density), rel_tol=1e-8)
                    and np.allclose(observed, center, atol=1e-9, rtol=0)
                    and np.allclose(tensor, inertia, atol=1e-12, rtol=1e-8)):
                centers[link.name] = observed.tolist()
                shapes[link.name] = shape
                measured.pop(i)
                break
        else:
            raise ValueError(f"Posed STEP placement or inertia differs for {link.name}")
    return dict(file=path.name, joints_rad=dict(zip((j.name for j in arm.actuated_joints()), q)),
                center_of_mass_world_m=centers, tool_position_world_m=pose.tool_position().tolist(),
                stock_clearance=stock_clearance(shapes, arm))


def sampled_stock_gaps(arm, poses, density):
    """Read posed STEP stock and retain whole-arm and forearm clearance witnesses."""
    kernel = require_kernel()
    samples = {}
    with TemporaryDirectory() as directory:
        for name, angles in poses.items():
            reading = _posed_step(Path(directory), arm, angles, density, kernel)["stock_clearance"]
            pairs = reading["pairs"]
            forearm = [row for row in pairs if "forearm" in row["links"]]
            samples[name] = dict(minimum=min(pairs,key=lambda row:row["distance_m"]),
                                 forearm_minimum=min(forearm,key=lambda row:row["distance_m"]),
                                 contact_or_overlap=[row for row in pairs if row["status"] != "separated"])
    def governing(key):
        pose = min(samples,key=lambda name:samples[name][key]["distance_m"])
        return dict(pose=pose, **samples[pose][key])
    return dict(pair_count_per_pose=len(pairs), checked_pairs=[row["links"] for row in pairs],
                adjacent_pairs_excluded=[[j.parent,j.child] for j in arm.joints if j.parent is not None],
                minimum=governing("minimum"), forearm_minimum=governing("forearm_minimum"), poses=samples)


def _sample_motion(bundle, arm, configurations, density, kernel, end_clearance, required):
    count = len(configurations)
    samples = []
    with TemporaryDirectory(dir=bundle) as directory:
        for index, angles in enumerate(configurations):
            clearance = (end_clearance if index == count-1 else
                         _posed_step(Path(directory), arm, angles, density, kernel)["stock_clearance"])
            closest = [p for p in clearance["pairs"] if p["links"] in clearance["closest_pairs"]]
            sample = dict(index=index, fraction=index/(count-1), joints_rad=angles,
                          min_distance_m=clearance["min_distance_m"], closest=closest)
            if required is not None:
                sample["acceptance"] = assess_clearance(clearance, required)
            samples.append(sample)
    worst = min(samples, key=lambda s: s["min_distance_m"])
    report = dict(method="discrete linear joint interpolation", samples=samples,
                  measured_min_m=worst["min_distance_m"], minimum_sample_index=worst["index"])
    if required is not None:
        assessment = dict(worst["acceptance"])
        assessment["failed_samples"] = [s for s in samples if not s["acceptance"]["passes"]]
        assessment["passes"] = not assessment["failed_samples"]
        assessment["sample_count"] = count
        assessment["sample_min_distances_m"] = [s["min_distance_m"] for s in samples]
        assessment["minimum_sample_index"] = worst["index"]
        if not assessment["passes"]:
            raise StockClearanceRejected(assessment)
        report["acceptance"] = assessment
    return report


def _check_paired_stock(paired, selected):
    if (any(paired["nominal_stock"].get(k) != selected[k] for k in ("upper_wall_m","forearm_wall_m","arm_link_mass_kg"))
            or not paired["point_cases"] or not all(point["root_stress"]["passes"] and point["tool_bending"]["passes"]
                                                    for point in paired["point_cases"])
            or ("service" in paired and not paired["service"]["passes"])):
        raise ValueError("Paired structural qualification differs from selected stock or contains a failed check")


def export_selected(selected, directory, *, pose_rad=None, qualification=None, min_stock_clearance_m=None,
                    clearance_from_rad=None, clearance_samples=None, nominal_sections=None):
    """Publish a new bundle after both solids and the URDF have been written."""
    if selected is None or not selected["passes"]:
        raise ValueError("No qualifying wall pair to export")
    if min_stock_clearance_m is not None:
        if pose_rad is None or not math.isfinite(min_stock_clearance_m) or min_stock_clearance_m < 0:
            raise ValueError("Minimum stock clearance needs a pose and a finite nonnegative threshold in metres")
    dest = Path(directory)
    if dest.exists():
        raise FileExistsError(f"Export directory already exists: {dest}")
    selection_result = selected.get("selection_result")
    selection_objective = "min-mass" if selection_result is None else selection_result.get("objective","min-worst-displacement")
    if selection_result is not None and any(selection_result.get(k) != selected[k] for k in
                                            ("upper_wall_m", "forearm_wall_m", "arm_link_mass_kg")):
        raise ValueError("Displacement selection result must match the nominal design")
    paired = selected.get("paired_structural_qualification")
    if paired is not None:
        _check_paired_stock(paired, selected)
    scenarios = selected.get("scenario_qualification")
    if scenarios is not None:
        groups = ["target_endpoints"]
        if scenarios["scope"].get("required_reserve_kg"):
            groups.append("reserve_endpoints")
        for case in scenarios["cases"].values():
            if "paired_increase_limits" in scenarios["scope"] and "paired_structural_qualification" not in case:
                raise ValueError("Scenario is missing its paired structural qualification")
            if "paired_structural_qualification" in case:
                record = case["paired_structural_qualification"]
                _check_paired_stock(record, selected)
                if record["payload_com_m"] != case["payload_com_m"]:
                    raise ValueError("Paired structural qualification differs from the scenario load center")
            for label in groups:
                endpoints = case[label]
                nominal = endpoints["nominal"]
                if (any(nominal[k] != selected[k] for k in ("upper_wall_m", "forearm_wall_m", "arm_link_mass_kg"))
                        or not all(row["passes"] for row in endpoints.values())):
                    raise ValueError("Scenario qualification differs from selected stock or contains a failed endpoint")
    sections = starting_sections()
    walls = {"upper_arm": selected["upper_wall_m"], "forearm": selected["forearm_wall_m"]}
    for link, wall in walls.items():
        sections[link] = replace(sections[link], wall_thickness_m=wall)
    if nominal_sections is not None:
        if set(nominal_sections) != set(sections) or any(nominal_sections[k].wall_thickness_m != v for k,v in walls.items()):
            raise ValueError("Full section geometry differs from selected tube gauges")
        sections = nominal_sections
    arm = build_arm(sections)
    density = get_material(arm.material_id).density_kg_m3
    if not math.isclose(arm.total_mass_kg(density), selected["arm_link_mass_kg"], rel_tol=1e-10):
        raise ValueError("Nominal assembly mass differs from the selected candidate")
    if pose_rad is not None:
        pose_rad = np.asarray(pose_rad, dtype=float)
        if pose_rad.shape != (arm.dof,) or not np.isfinite(pose_rad).all() or not arm.within_limits(pose_rad, tol=0):
            raise ValueError("Export pose must specify six finite joint angles within the joint limits")
    configurations = None
    if clearance_from_rad is not None or clearance_samples is not None:
        configurations = joint_segment_samples(clearance_from_rad, pose_rad, clearance_samples)
    if qualification is not None and qualification.get("status") != "geometry_only":
        endpoints = qualification.get("endpoints", {})
        nominal = endpoints.get("nominal", {})
        poses = qualification.get("scope", {}).get("poses_rad", {})
        if (qualification.get("status") != "qualified_static" or pose_rad is None
                or poses != {qualification.get("waypoint"): pose_rad.tolist()}
                or any(nominal.get(field) != selected[field] for field in ("upper_wall_m", "forearm_wall_m"))
                or set(endpoints) != set(selected.get("endpoints", {"nominal": selected}))
                or not all(row.get("passes") for row in endpoints.values())):
            raise ValueError("Pose qualification does not match the selected geometry and export pose")
    segment = (qualification or {}).get("sampled_segment")
    if segment and [s["joints_rad"] for s in segment["samples"]] != configurations:
        raise ValueError("Static qualification samples differ from the CAD segment")
    kernel = require_kernel()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temporary:
        bundle = Path(temporary) / "bundle"
        bundle.mkdir()
        urdf_path = bundle / "arm.urdf"
        urdf_path.write_text(assembly_to_urdf(arm, density, envelopes=True))
        urdf = ET.parse(urdf_path)
        parts = {}
        for link in arm.links:
            if link.name not in walls:
                continue
            section = sections[link.name]
            filename = f"{link.name}.step"
            solid = export_step(link.length_m, section.outer_width_m, section.outer_height_m,
                                section.wall_thickness_m, bundle / filename, density,
                                link.mass_kg(density), kernel=kernel, link_frame=True)
            inertial = urdf.find(f"./link[@name='{link.name}']/inertial")
            measured = _check_mass_properties(bundle / filename, inertial, density, kernel)
            parts[link.name] = dict(file=filename, length_m=link.length_m, outer_width_m=section.outer_width_m,
                                    outer_height_m=section.outer_height_m, wall_m=section.wall_thickness_m,
                                    mass_kg=solid.mass_kg, volume_m3=solid.volume_m3, step_readback=measured)
            _check_tube_dimensions(link.name, parts[link.name], density, measured)
        manifest = dict(selection_objective=selection_objective, geometry="nominal tube stock", urdf="arm.urdf", material=arm.material_id,
                        density_kg_m3=density, arm_link_mass_kg=arm.total_mass_kg(density), parts=parts)
        if nominal_sections is not None:
            manifest["nominal_sections_m"] = {name:asdict(section) for name,section in sections.items()}
        for key in ("motion_gauge_qualification","static_gauge_qualification"):
            if key in selected:
                manifest[key] = selected[key]
                manifest["tool_kinematics"] = _check_tool_kinematics(urdf, arm, selected[key]["poses_rad"])
        if paired is not None:
            manifest["paired_structural_qualification"] = paired
        if scenarios is not None:
            manifest["payload_scenario_qualification"] = scenarios
        if selection_result is not None:
            manifest["selection_result"] = selection_result
        if pose_rad is not None:
            manifest["posed_assembly"] = _posed_step(bundle, arm, pose_rad, density, kernel)
            clearance = manifest["posed_assembly"]["stock_clearance"]
            if clearance_from_rad is not None:
                manifest["posed_assembly"]["sampled_stock_clearance"] = _sample_motion(
                    bundle, arm, configurations, density, kernel,
                    clearance, min_stock_clearance_m)
            elif min_stock_clearance_m is not None:
                assessment = assess_clearance(clearance, min_stock_clearance_m)
                if not assessment["passes"]:
                    raise StockClearanceRejected(assessment)
                clearance["acceptance"] = assessment
            manifest["posed_assembly"]["qualification"] = qualification or {"status": "geometry_only"}
        (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
        bundle.rename(dest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit selected-stock STEP and URDF inertia against the specified tube walls")
    parser.add_argument("directory", type=Path, help="Existing selected-stock export directory")
    parser.add_argument("--replay-static", action="store_true", help="Also rerun the nominal static load checks from the bundle manifest")
    parser.add_argument("--replay-static-endpoints", action="store_true",
                        help="Also replay nominal and all specified static wall endpoints")
    args = parser.parse_args()
    try:
        result = audit_stock_inertia(args.directory)
        if args.replay_static or args.replay_static_endpoints:
            result["nominal_static_replay"] = replay_static_nominal(args.directory, include_endpoints=args.replay_static_endpoints)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, ModuleNotFoundError) as exc:
        parser.exit(2, f"Stock inertia audit failed: {exc}\n")
