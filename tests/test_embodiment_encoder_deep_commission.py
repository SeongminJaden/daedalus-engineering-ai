import pytest
from projects.manipulator import embodiment_encoder_deep_commission as study


def test_reject_static_donor_substituted_for_changed_design():
    plan=dict(payload_kg=.100,clock_ticks=[64,16,64],section_mm=list(study.SECTION),
              parent_arm_sha256="old",design=dict(arm_sha256="old"))
    with pytest.raises(ValueError,match="identity"):
        study.validate_handoffs(dict(plan=plan,plan_sha256=study.enc.io.digest(plan)))


def test_failed_torque_cannot_authorize_hold_or_motion():
    state=dict(q_rad=[0.]*6,qd_rad_s=[0.]*6,reference_q_rad=[0.]*6)
    plan=dict(payload_kg=.100,clock_ticks=[64,16,64],section_mm=list(study.SECTION),reset=state,
              parent_arm_sha256="donor",design=dict(arm_sha256="new",mass_kg=1.188),
              caps=dict(requested_torque_nm=3.70,stress_pa=92000.,mass_kg=1.20))
    trace=[state]
    run=dict(trace=trace,trace_sha256=study.enc.io.digest(trace),peak_requested_nm=3.701,stress_pa=0.,
             checks=dict.fromkeys(study.enc.cam.seq.prior.replay.source.parent.commissioning.MOTION_GATES,True))
    phase=dict(run=run,released=False,failures=["requested_torque_nm"])
    out=dict(plan=plan,plan_sha256=study.enc.io.digest(plan),commissioning=dict(movement=phase,hold=None),release=None,run=None)
    study.validate_handoffs(out)
    phase["released"]=True
    with pytest.raises(ValueError,match="authorization"):
        study.validate_handoffs(out)
