"""Hand off the nominal tube stock and arm inertias from a wall selection."""
from dataclasses import replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from core.assembly.urdf import assembly_to_urdf
from core.materials import get_material
from geometry.cad_export.hollow_rect import export_step
from geometry.cad_export.kernel import require_kernel
from .arm import build_arm, starting_sections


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
        parts = {}
        for link in arm.links:
            if link.name not in walls:
                continue
            section = sections[link.name]
            filename = f"{link.name}.step"
            solid = export_step(link.length_m, section.outer_width_m, section.outer_height_m,
                                section.wall_thickness_m, bundle / filename, density,
                                link.mass_kg(density), kernel=kernel)
            parts[link.name] = dict(file=filename, length_m=link.length_m, outer_width_m=section.outer_width_m,
                                    outer_height_m=section.outer_height_m, wall_m=section.wall_thickness_m,
                                    mass_kg=solid.mass_kg, volume_m3=solid.volume_m3)
        (bundle / "arm.urdf").write_text(assembly_to_urdf(arm, density, envelopes=True))
        manifest = dict(geometry="nominal tube stock", urdf="arm.urdf", material=arm.material_id,
                        density_kg_m3=density, arm_link_mass_kg=arm.total_mass_kg(density), parts=parts)
        (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
        bundle.rename(dest)
    return manifest
