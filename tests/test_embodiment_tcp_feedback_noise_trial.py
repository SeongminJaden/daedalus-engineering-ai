import numpy as np
import pytest
from projects.manipulator import embodiment_tcp_feedback_noise_trial as study


def test_noise_is_local_and_precedes_inverse_calibration():
    rot,_=study.prior.adapter.demo.frame(study.prior.adapter.PLAN["evaluation_frame"])
    scale=np.asarray(study.prior.adapter.PLAN["sensor_scale_xyz"])
    sensor=dict(rotation=rot,scale=scale,coeff=1/scale)
    origin=np.array([.4,.2,.1]);true=origin+[.02,-.05,.01]
    draw=study.noise_sequence()[0]
    unperturbed=study.f.sensor_tcp(origin,true,sensor,"corrected")
    assert np.array_equal(unperturbed,study.f.sensor_tcp(origin,true,sensor,"corrected",noise_local_m=None))
    changed=study.f.sensor_tcp(origin,true,sensor,"corrected",noise_local_m=draw)
    assert np.allclose(changed-unperturbed,rot@(draw/scale),rtol=0,atol=1e-15)
    assert not np.allclose(changed-unperturbed,rot@draw,rtol=0,atol=1e-9)
    for invalid in ([0,1],[0,np.nan,0]):
        with pytest.raises(ValueError):
            study.f.sensor_tcp(origin,true,sensor,"corrected",noise_local_m=invalid)


def test_draws_match_seed_and_reject_invalid_stream_before_run():
    seq=study.noise_sequence()
    expected=np.random.Generator(np.random.PCG64(8111)).normal(0.,.001,(64,3))
    np.testing.assert_array_equal(seq,expected)
    assert np.unique(seq,axis=0).shape==(64,3)
    with pytest.raises(ValueError,match="per controller tick"):
        study.f.movement(*([None]*9),noise_local_m=seq[:-1])
