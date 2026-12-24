import numpy as np
import pytest
from projects.manipulator import embodiment_short_length_noise as audit


def setup():
    arm=audit.FACTORY._changed_forearm_length(audit.FACTORY.build_arm(),-.02)
    actual=audit.FACTORY._changed_forearm_length(arm,.000217)
    observations=[audit.calibration.observe(actual,q) for q in audit.calibration.FIT_Q]
    return arm,observations


def test_signed_noise_and_independent_length_error():
    arm,rows=setup()
    x=np.array([audit.forward_kinematics(arm,r["q_rad"]).link_transforms["forearm"][:3,0] for r in rows])
    x-=x.mean(axis=0)
    # Centered x sums to zero; removing the mean of the noise is unnecessary here.
    expected=np.sum(x*np.array(audit.NOISE_M))/np.sum(x*x)
    for sign in (1,-1):
        noisy,model=audit.fit(arm,rows,sign)
        assert model["delta_m"]==pytest.approx(.000217+sign*expected,abs=1e-15)
        for a,b in zip(rows,noisy,strict=True):
            assert np.linalg.norm(np.subtract(a["tcp_m"],b["tcp_m"]))==pytest.approx(.00005,abs=1e-15)


def test_holdout_cannot_affect_fit(monkeypatch):
    arm,rows=setup()
    a=audit.fit(arm,rows,1)
    monkeypatch.setattr(audit,"CHECK_NOISE_M",(.01,.02,.03))
    assert a==audit.fit(arm,rows,1)
    with pytest.raises(ValueError,match="order"):
        audit.fit(arm,list(reversed(rows)),1)
    with pytest.raises(ValueError,match="sign"):
        audit.fit(arm,rows,0)


def test_tampered_archive(tmp_path):
    p=tmp_path/"wrong"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        audit.study(p)
