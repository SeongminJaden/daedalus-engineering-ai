"""Hand off the nominal tube stock and arm inertias from a wall selection."""
from dataclasses import replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import numpy as np

from core.assembly.kinematics import forward_kinematics
from core.assembly.urdf import assembly_to_urdf
from core.materials import get_material
from geometry.cad_export.assembly import export_assembly_step
from geometry.cad_export.hollow_rect import export_step, import_step
from geometry.cad_export.kernel import require_kernel
from physics.dynamics.inertia import link_inertia
from .arm import build_arm, starting_sections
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
    origin = inertial.find("origin")
    if any(float(v) != 0 for v in origin.get("rpy").split()):
        raise ValueError("Expected URDF inertia axes aligned with the link frame")
    if not math.isclose(mass, float(inertial.find("mass").get("value")), rel_tol=1e-8):
        raise ValueError(f"{step.name} mass differs from the URDF")
    if not np.allclose(center, list(map(float, origin.get("xyz").split())), rtol=0, atol=1e-9):
        raise ValueError(f"{step.name} center of mass differs from the URDF")
    for label, moment in moments.items():
        if not math.isclose(moment, float(inertial.find("inertia").get(label)), rel_tol=1e-8, abs_tol=1e-12):
            raise ValueError(f"{step.name} centroidal {label} differs from the URDF")
    return dict(mass_kg=mass, center_of_mass_link_m=center.tolist(), centroidal_inertia_kg_m2=moments)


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


def export_selected(selected, directory, *, pose_rad=None, qualification=None, min_stock_clearance_m=None):
    """Publish a new bundle after both solids and the URDF have been written."""
    if selected is None or not selected["passes"]:
        raise ValueError("No qualifying wall pair to export")
    if min_stock_clearance_m is not None:
        if pose_rad is None or not math.isfinite(min_stock_clearance_m) or min_stock_clearance_m < 0:
            raise ValueError("Minimum stock clearance needs a pose and a finite nonnegative threshold in metres")
    dest = Path(directory)
    if dest.exists():
        raise FileExistsError(f"Export directory already exists: {dest}")
    sections = starting_sections()
    walls = {"upper_arm": selected["upper_wall_m"], "forearm": selected["forearm_wall_m"]}
    for link, wall in walls.items():
        sections[link] = replace(sections[link], wall_thickness_m=wall)
    arm = build_arm(sections)
    density = get_material(arm.material_id).density_kg_m3
    if not math.isclose(arm.total_mass_kg(density), selected["arm_link_mass_kg"], rel_tol=1e-10):
        raise ValueError("Nominal assembly mass differs from the selected candidate")
    if pose_rad is not None:
        pose_rad = np.asarray(pose_rad, dtype=float)
        if pose_rad.shape != (arm.dof,) or not np.isfinite(pose_rad).all() or not arm.within_limits(pose_rad, tol=0):
            raise ValueError("Export pose must specify six finite joint angles within the joint limits")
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
        manifest = dict(geometry="nominal tube stock", urdf="arm.urdf", material=arm.material_id,
                        density_kg_m3=density, arm_link_mass_kg=arm.total_mass_kg(density), parts=parts)
        if pose_rad is not None:
            manifest["posed_assembly"] = _posed_step(bundle, arm, pose_rad, density, kernel)
            if min_stock_clearance_m is not None:
                clearance = manifest["posed_assembly"]["stock_clearance"]
                assessment = assess_clearance(clearance, min_stock_clearance_m)
                if not assessment["passes"]:
                    raise StockClearanceRejected(assessment)
                clearance["acceptance"] = assessment
            manifest["posed_assembly"]["qualification"] = qualification or {"status": "geometry_only"}
        (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
        bundle.rename(dest)
    return manifest
