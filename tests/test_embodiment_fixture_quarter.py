from copy import deepcopy

import pytest
from projects.manipulator import embodiment_fixture_early as early
from projects.manipulator import embodiment_fixture_quarter as quarter


def test_first_twelve_guard_and_fit_timing(monkeypatch):
    rows = [dict(start_s=max(i-1,0)/96,end_s=i/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                 applied_nm=None if i==0 else [0.]*6) for i in range(13)]
    def insufficient(arm,history,intervals):
        assert intervals == 12 and len(history)==13 and history[-1]["end_s"]==.125
        return dict(status="insufficient_torque_sensitivity",mass_kg=None)
    monkeypatch.setattr(early,"estimate",insufficient)
    fit = early.fit_first(None,rows,intervals=12)
    assert fit["update_index"] == 13 and fit["update_s"] == 13/96 and fit["mass_kg"] is None
    with pytest.raises(ValueError):
        early.fit_first(None,rows)
    rows[-1]["applied_nm"][0] = 10.001
    with pytest.raises(ValueError,match="bounded torques"):
        early.fit_first(None,rows,intervals=12)


def test_compare_signed_changes_and_early_stop():
    source = quarter.source()["cases"][0]
    new = deepcopy(source)
    new["early"]["at_2s"]["position_norm_m"] += .001
    result = quarter.compare(source,new)
    assert result["reductions_vs_48_intervals"]["terminal_position_norm_m"] == pytest.approx(-.001)
    new["status"] = "sampled_joint_travel_violation"
    assert quarter.compare(source,new)["reductions_vs_48_intervals"] is None
    new["task_sha256"] = "wrong"
    with pytest.raises(ValueError,match="identity"):
        quarter.compare(source,new)
