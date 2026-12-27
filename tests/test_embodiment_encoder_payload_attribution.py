import pytest
from projects.manipulator import embodiment_encoder_payload_attribution as study


def test_signed_inequalities_and_empty_intersection():
    assert study.torque_interval([2.,0.],[-2.,2.],1.,1.) == [.25,.5]
    assert study.torque_interval([2.],[2.],1.,1.) is None
    assert study.torque_interval([0.],[0.],1.,1.) == [0.,1.]
    with pytest.raises(ValueError):
        study.torque_interval([0.],[1.],1.,0.)


def test_matched_posture_controls_and_unchanged_gates():
    d=study.report()
    assert len(d["rows"])==4
    for r in d["rows"]:
        samples=r["samples"]
        assert not samples[-1]["eligible"]
        assert [s["payload_kg"] for s in samples]==list(study.PAYLOADS_KG)
        for s in samples:
            assert s["checks"]["position"]==(r["policy"]=="radial")
            assert s["checks"]["mass"]==(r["design"]=="short")
            interval=r["affine_torque_only_range_kg"]
            assert s["checks"]["holding"]==(interval is not None and interval[0]<=s["payload_kg"]<=interval[1])
