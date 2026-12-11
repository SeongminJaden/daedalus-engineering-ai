"""Hand off the nominal tube stock and arm inertias from a wall selection."""
from dataclasses import replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import numpy as np

from core.assembly.urdf import assembly_to_urdf
from core.materials import get_material
from geometry.cad_export.hollow_rect import export_step, import_step
from geometry.cad_export.kernel import require_kernel
from .arm import build_arm, starting_sections


def _check_mass_properties(step, inertial, density, kernel):
    """Integrate the re-imported millimetre STEP in its link frame."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    part = import_step(step, kernel)
    shape = part.wrapped if kernel.name == "build123d" else part.val().wrapped
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    mass = props.Mass() * density * 1e-9
    center = np.asarray(props.CentreOfMass().Coord()) * 1e-3
    tensor = props.MatrixOfInertia()
    axes = "xyz"
    moments = {f"i{axes[r]}{axes[c]}": tensor.Value(r+1, c+1) * density * 1e-15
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


def export_selected(selected, directory):
    """Publish a new bundle after both solids and the URDF have been written."""
    if selected is None or not selected["passes"]:
        raise ValueError("No qualifying wall pair to export")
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
        (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
        bundle.rename(dest)
    return manifest
