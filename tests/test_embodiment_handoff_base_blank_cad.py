import hashlib
import json

import numpy as np
import pytest
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from projects.manipulator import embodiment_handoff_base_blank_cad as study


def test_published_step_shape_mass_and_frame():
    m = json.loads((study.OUTPUT/"manifest.json").read_bytes())
    path = study.OUTPUT/m["step_file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==m["step_sha256"]
    model = study.import_step(path,study.require_kernel())
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(model.wrapped,props)
    assert len(model.solids())==1 and model.is_valid
    assert props.Mass()==pytest.approx(150*(90*150-80*140),rel=1e-11)
    assert m["density_kg_m3"]*props.Mass()/1e9==pytest.approx(.9315)
    assert props.CentreOfMass().Coord()==pytest.approx((75.,0.,0.),abs=1e-9)
    np.testing.assert_array_equal(m["parent_joint"]["origin"],np.eye(4))
    assert m["parent_joint"]["name"]=="j1_base_yaw" and m["parent_joint"]["child"]=="base_column"


def test_regeneration_pins_source_and_preserves_unresolved_interfaces(tmp_path):
    old = json.loads((study.OUTPUT/"manifest.json").read_bytes())
    new = study.export(tmp_path)
    assert new["source"]==dict([study.SOURCE])
    assert new["design_sha256"]==study.DESIGN
    assert new["readback"]==old["readback"] and new["section_m"]==old["section_m"]
    assert all(new[k] is None for k in ("mating_geometry","fastening_pattern","tolerances","manufacturing_qualification"))


def test_reject_eccentric_cavity_and_wrong_archived_mass(tmp_path):
    kernel=study.require_kernel()
    b=kernel.module
    s=study.grid.repair.source.choice.prior.sim.build_arm().link("base_column").genome.section
    s.outer_height_m=.15
    # Same outer bounds and volume; deliberately shift the cavity one millimetre in Y.
    blank=(b.Box(150,150,90)-b.Box(170,140,80).translate((0,1,0))).translate((75,0,0))
    path=tmp_path/"eccentric.step"
    b.export_step(blank,str(path))
    with pytest.raises(ValueError,match="end loops"):
        study.verify(path,.15,s,2700.,.9315,kernel)
    with pytest.raises(ValueError,match="mass"):
        study.verify(study.OUTPUT/"base-column.step",.15,s,2700.,.9,kernel)
