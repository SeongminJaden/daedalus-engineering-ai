import pytest
from projects.manipulator import embodiment_encoder_empty_commission as study


def test_failed_predecessor_cannot_release_or_execute():
    state={"q_rad":[1.],"qd_rad_s":[0.],"reference_q_rad":[1.]}
    trace=[dict(state)]
    plan=dict(reset=state,payload_kg=0.,clock_ticks=[64,16,64])
    phase=dict(run=dict(trace=trace,trace_sha256=study.enc.io.digest(trace)),released=False)
    record=dict(plan=plan,plan_sha256=study.enc.io.digest(plan),commissioning=dict(movement=phase,hold=None),
                release=None,run=None)
    study.validate_handoffs(record)
    record["release"]=state
    with pytest.raises(ValueError,match="release"):
        study.validate_handoffs(record)
    record["release"]=None
    record["commissioning"]["hold"]=phase
    with pytest.raises(ValueError,match="after failure"):
        study.validate_handoffs(record)


def test_reject_other_payload_even_with_internally_consistent_seal():
    plan=dict(payload_kg=.150,clock_ticks=[64,16,64])
    with pytest.raises(ValueError,match="unloaded"):
        study.validate_handoffs(dict(plan=plan,plan_sha256=study.enc.io.digest(plan)))
