"""Export the short arm's registered 90 × 150 mm base-column blank in its link frame."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from geometry.cad_export.hollow_rect import export_step, import_step
from geometry.cad_export.kernel import require_kernel
from . import embodiment_demo_handoff_base_grid as grid

SOURCE = ("embodiment-demo-handoff-base-grid-v1.json",
          "baaf8318e6822fe4fd97e996db1415ea8ff6196fe441d5a7e6ea79df58076706")
DESIGN = "051e0521cef95f4ab0f89b8f4cd144b8d97390d8336484eb6907868c3eea55e7"
OUTPUT = Path(__file__).resolve().parents[2]/"artifacts/design/handoff-short-base-90x150"


def verify(path, length, section, density, expected_mass, kernel):
    solid = import_step(path,kernel)
    if len(solid.solids())!=1 or not solid.is_valid:
        raise ValueError("Expected one valid STEP solid")
    h,w,t = section.outer_height_m, section.outer_width_m, section.wall_thickness_m
    box = solid.bounding_box()
    bounds = np.asarray([list(box.min),list(box.max)])/1000
    if not np.allclose(bounds,[[0,-h/2,-w/2],[length,h/2,w/2]],atol=1e-9,rtol=0):
        raise ValueError("STEP origin, axes or stock dimensions differ")
    # Verify both cavity openings directly. Bounds and total volume alone
    # would also accept an eccentric through-hole with the same dimensions.
    vertices = np.asarray([list(v.center()) for v in solid.vertices()])/1000
    expected = [[x,sy*(h/2-inset),sz*(w/2-inset)] for x in (0,length)
                for inset in (0,t) for sy in (-1,1) for sz in (-1,1)]
    if len(vertices)!=16 or any(np.min(np.linalg.norm(vertices-p,axis=1))>1e-9 for p in expected):
        raise ValueError("STEP end loops disagree with concentric hollow section")
    volume = float(solid.volume)/1e9
    analytic = length*(w*h-(w-2*t)*(h-2*t))
    if not np.isclose(volume,analytic,atol=1e-13,rtol=0):
        raise ValueError("STEP volume differs from analytic stock")
    if not np.isclose(volume*density,expected_mass,atol=1e-9,rtol=0):
        raise ValueError("STEP mass differs from design archive")
    return dict(valid=True,solid_count=1,bounds_m=bounds.tolist(),verified_end_vertices=len(vertices),
                cavity_yz_m=[h-2*t,w-2*t],volume_m3=volume,analytic_volume_m3=analytic,
                volume_implied_mass_kg=volume*density,archived_mass_kg=expected_mass)


def export(directory=OUTPUT):
    prior = grid.repair.source.choice.prior
    data = prior.load(*SOURCE)
    candidate, = [c for c in data["cases"] if c["design_sha256"]==DESIGN]
    arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
    if prior.sim._digest(arm.model_dump(mode="json"))!=data["source_design_sha256"]:
        raise ValueError("Original assembly hash differs")
    link = arm.link("base_column")
    s = link.genome.section
    s.outer_height_m = candidate["height_mm"]/1000
    if (prior.sim._digest(arm.model_dump(mode="json"))!=DESIGN or
            (s.outer_width_m*1000,s.wall_thickness_m*1000)!=(candidate["width_mm"],candidate["wall_mm"])):
        raise ValueError("Repaired design dimensions differ")
    joint, = [j for j in arm.joints if j.child==link.name]
    kernel = require_kernel()
    if kernel.name!="build123d":
        raise ValueError("This STEP validation requires build123d/OpenCascade")
    path = Path(directory)/"base-column.step"
    section = s.model_dump(mode="json")
    export_step(link.length_m,**section,path=path,density_kg_m3=data["density_kg_m3"],analytic_mass_kg=candidate["mass_kg"],
                mass_tolerance=1e-9,kernel=kernel,link_frame=True)
    checks = verify(path,link.length_m,s,data["density_kg_m3"],candidate["mass_kg"],kernel)
    manifest = dict(schema="daedalus.handoff_base_blank_cad.v1",source=dict([SOURCE]),source_design_sha256=data["source_design_sha256"],
                    design_sha256=DESIGN,link_id=link.name,link_sha256=prior.sim._digest(link.model_dump(mode="json")),
                    length_m=link.length_m,section_m=section,material_id=link.genome.material_id,
                    density_kg_m3=data["density_kg_m3"],frame="Local base_column frame: +X from proximal face; centered Y height and Z width.",
                    parent_joint=joint.model_dump(mode="json"),step_file=path.name,step_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    readback=checks,mating_geometry=None,fastening_pattern=None,tolerances=None,manufacturing_qualification=None,
                    scope="Parametric hollow stock blank. Mounting, bearings, joining and assembly mass are unresolved.")
    (path.parent/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2,allow_nan=False)+"\n")
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    export(parser.parse_args().output)
