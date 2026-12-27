import pytest
from projects.manipulator import embodiment_encoder_light_gauge_commission as study


def test_registered_modification_and_control():
    source=study.enc.io.pinned(study.controls.CONTROL)
    orig,_,_=study.controls.inputs(source)
    w,h,t=orig["section_mm"]
    assert tuple(study.SECTION)==(w,h,t-.5)
    assert orig["clock_ticks"]==[64,16,64] and orig["payload_kg"]==study.MASS
    assert source["run"]["peak_requested_nm"]>orig["caps"]["requested_torque_nm"]
    assert source["checks"]["tracking"]


def test_reject_unrevised_arm_and_mixed_wall_start():
    plan=dict(payload_kg=study.MASS,clock_ticks=[64,16,64],section_mm=list(study.SECTION),
              parent_arm_sha256="donor",design=dict(arm_sha256="donor"))
    def verify():
        study.validate_handoffs(dict(plan=plan,plan_sha256=study.enc.io.digest(plan)))
    with pytest.raises(ValueError,match="identity"):
        verify()
    plan["design"]["arm_sha256"]="changed"
    plan["section_mm"]=[40,90,3.5]
    with pytest.raises(ValueError,match="protocol"):
        verify()
