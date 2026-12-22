"""Export the registered long, 2 mm wall Pareto tube blank in its link frame."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from geometry.cad_export.hollow_rect import analytic_volume, export_step, import_step, solid_volume_m3
from geometry.cad_export.kernel import require_kernel
from .embodiment_pilot import _digest
from .embodiment_transfer_fixture import load

PARETO = ("embodiment-heldout-policy-pareto-v1.json",
          "8c65cb58e9338bded13992f343b26aa13ba3db0dd802096329bf8ed72e897c37")
STRUCTURE = "embodiment-heldout-policy-structure-v1.json"
DESIGN = "51935a1b4157d3efd88180fe0cda3af2b9c46a4c193a3420203e4dfc818ff6d2"
OUTPUT = Path(__file__).resolve().parents[2] / "artifacts/design/heldout-long-2mm-forearm"


def verify(step, length, section, density, archived_mass, kernel):
    solid = import_step(step, kernel)
    box = solid.bounding_box()
    bounds = [[v / 1000 for v in corner] for corner in (box.min, box.max)]
    h, w = section["outer_height_m"], section["outer_width_m"]
    expected = [[0, -h/2, -w/2], [length, h/2, w/2]]
    volume = solid_volume_m3(solid, kernel)
    analytic = analytic_volume(length, **section)
    if len(solid.solids()) != 1 or not solid.is_valid:
        raise ValueError("STEP must contain one valid solid")
    if any(not math.isclose(x, y, abs_tol=1e-10, rel_tol=0)
           for corner, target in zip(bounds, expected) for x, y in zip(corner, target)):
        raise ValueError("STEP bounds disagree with the link frame")
    if not math.isclose(volume, analytic, rel_tol=1e-9):
        raise ValueError("STEP volume disagrees with the hollow section")
    if not math.isclose(volume * density, archived_mass, rel_tol=1e-9):
        raise ValueError("STEP mass disagrees with archived forearm mass")
    return dict(solid_count=1, bounds_m=bounds, volume_m3=volume, analytic_volume_m3=analytic,
                mass_kg=volume*density, archived_mass_kg=archived_mass)


def export(directory=OUTPUT):
    pareto = load(*PARETO)
    choice, = (r for r in pareto["candidates"] if r["design_sha256"] == DESIGN)
    structure = load(STRUCTURE, pareto["structure_sha256"])
    case, = (r for r in structure["cases"] if r["design_sha256"] == DESIGN)
    if DESIGN not in pareto["frontier"] or _digest(case) != choice["section_case_sha256"]:
        raise ValueError("Frontier or section provenance mismatch")
    section = case["section"]
    length = case["length_m"]
    mass = choice["forearm_mass_kg"]
    density = structure["density_kg_m3"]
    kernel = require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("This readback requires build123d")
    step = Path(directory) / "forearm.step"
    export_step(length, **section, path=step, density_kg_m3=density, analytic_mass_kg=mass,
                mass_tolerance=1e-9, kernel=kernel, link_frame=True)
    checks = verify(step, length, section, density, mass, kernel)
    manifest = dict(schema="daedalus.heldout_forearm_cad.v1", pareto_sha256=PARETO[1],
                    structure_sha256=pareto["structure_sha256"], design_sha256=DESIGN,
                    source_design_sha256=choice["source_design_sha256"], section_case_sha256=_digest(case),
                    length_m=length, **section, density_kg_m3=density, frame="X from proximal face, Y height, Z width",
                    kernel=kernel.name, step_file=step.name, step_sha256=hashlib.sha256(step.read_bytes()).hexdigest(),
                    readback=checks, scope="Full-scale tube blank. Joint interfaces and manufacturing qualification unassessed.")
    (step.parent / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    export(parser.parse_args().output)
