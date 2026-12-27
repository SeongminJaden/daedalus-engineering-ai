import numpy as np
import pytest
from projects.manipulator import embodiment_tcp_scale_feedback as trial


def test_relative_sensor_observed_at_each_position():
    rot,_=trial.prior.adapter.demo.frame(trial.prior.adapter.PLAN["evaluation_frame"])
    scale=np.array(trial.prior.adapter.PLAN["sensor_scale_xyz"])
    sensor=dict(rotation=rot,scale=scale,coeff=1/scale)
    origin=np.array([.4,.1,.05])
    for mode in trial.MODES:
        assert np.array_equal(trial.sensor_tcp(origin,origin,sensor,mode),origin)
    moved=origin+rot@np.array([.10,0.,0.])
    unc=trial.sensor_tcp(origin,moved,sensor,"uncorrected")
    assert np.linalg.norm(unc-moved)==pytest.approx(.005)
    assert np.allclose(trial.sensor_tcp(origin,moved,sensor,"corrected"),moved,rtol=0,atol=1e-15)
    assert np.allclose(trial.sensor_tcp(origin,moved,sensor,"clean"),moved,rtol=0,atol=1e-15)
    with pytest.raises(ValueError):
        trial.sensor_tcp(origin,moved,sensor,"other")


def test_sensor_error_drives_negative_feedback_and_retains_posture():
    jac=np.column_stack((np.eye(3),np.zeros((3,3))))
    qerr=np.array([0.,0.,0.,.1,-.1,.05])
    e=trial.feedback_error(qerr,np.array([-.005,0.,0.]),jac)
    assert e[0]==pytest.approx(-.005/(1+trial.DAMPING**2))
    assert np.array_equal(e[3:],qerr[3:])
    assert np.array_equal(trial.feedback_error(qerr,np.zeros(3),np.zeros((3,6))),qerr)


def test_record_rejects_changed_observation_and_plan():
    import json
    from copy import deepcopy

    path = trial.prior.adapter.fmt.ROOT / "embodiment-tcp-scale-feedback-v1.json"
    record = json.loads(path.read_text())
    trial.validate(record)
    changed = deepcopy(record)
    case = changed["cases"]["corrected"]
    case["run"]["trace"][2]["observation"]["measured_tcp_m"][0] += .001
    digest = trial.io.digest(case["run"]["trace"])
    case["run"]["trace_sha256"] = case["summary"]["trace_sha256"] = digest
    with pytest.raises(ValueError, match="Changed observation"):
        trial.validate(changed)
    changed = deepcopy(record)
    changed["plan"]["ticks"] = 32
    with pytest.raises(ValueError, match="Changed experiment"):
        trial.validate(changed)
