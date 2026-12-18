import numpy as np
import pytest

from projects.manipulator import embodiment_history_window as study
from projects.manipulator import embodiment_payload_estimate as estimator


def test_prespecified_window_uses_same_newest_sample_and_adds_24_intervals(monkeypatch):
    monkeypatch.setattr(estimator,"inverse_dynamics",lambda *args:np.zeros(6))
    monkeypatch.setattr(estimator,"point_terms",lambda *args:(np.zeros((6,6)),np.ones(6),np.zeros(6)))
    rows = [dict(start_s=i,end_s=i+1,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                 applied_nm=[.4 if i<=24 else .6]*6) for i in range(49)]
    control = estimator.estimate(None,rows)
    longer = estimator.estimate(None,rows,intervals=study.INTERVALS)
    assert control["mass_kg"]==pytest.approx(.6)
    assert longer["mass_kg"]==pytest.approx(.5)
    assert longer["last_sample_s"]==control["last_sample_s"]==49
    assert longer["first_sample_s"]==1 and control["first_sample_s"]==25
    assert estimator.estimate(None,rows[1:],intervals=48)["mass_kg"] is None


@pytest.mark.parametrize("count",[0,-1,True,2.5])
def test_unusable_window_rejected(count):
    with pytest.raises(ValueError,match="positive integer"):
        estimator.estimate(None,[],intervals=count)


def test_failed_transfer_cannot_yield_completed_comparison():
    prior = dict(samples=[dict(tick=192,position_norm_m=.001)],criterion={"ever_qualified":True})
    actual = dict(role="baseline",samples=[],criterion={"ever_qualified":False},transfer_matches_archive=False,control_fit=None)
    result = study.comparison(prior,actual)
    assert not result["verified_control"] and result["terminal_error_change_m"] is None
    assert result["longer_at_4s"] is None
