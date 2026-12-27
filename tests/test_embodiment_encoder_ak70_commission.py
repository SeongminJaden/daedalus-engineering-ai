import pytest
from projects.manipulator import embodiment_encoder_ak70_commission as study


def test_drive_mass_and_rotor_bookkeeping():
    control=study.enc.io.pinned(study.controls.CONTROL)
    old=control["plan"]["design"]
    a,b=study.part(old["drive"]),study.part(study.DRIVE)
    assert a["inertia_kg_m2"]==old["inertia_kg_m2"]
    assert b["ratio"]==10 and b["inertia_kg_m2"]==pytest.approx(.007534788)
    assert b["rated_torque_nm"]==8.3 and b["nominal_voltage_v"]==48
    assert old["mass_kg"]-a["mass_kg"]+b["mass_kg"]==pytest.approx(.8591544384615386)
    assert b["documents"] and b["value_sources"]


def test_gate_rejects_changed_name_with_donor_rotor():
    old=study.enc.io.pinned(study.controls.CONTROL)["plan"]["design"]
    p=dict(payload_kg=.1,clock_ticks=[64,16,64],section_mm=[40,90,3.5],parent_design=old,design=dict(old,drive=study.DRIVE))
    with pytest.raises(ValueError,match="rotor replacement"):
        study.validate_handoffs(dict(plan=p,plan_sha256=study.enc.io.digest(p)))
