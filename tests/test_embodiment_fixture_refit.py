import pytest

from projects.manipulator import embodiment_fixture_refit as study


def test_refit_receives_only_matched_48_intervals(monkeypatch):
    trace=[dict(start_s=i/96,end_s=(i+1)/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                applied_nm=[1.]*6,privileged="unused") for i in range(191)]
    expected=dict(raw_history_sha256=study.history_digest(trace[-49:]))
    def fit(arm,data,intervals):
        assert intervals==48 and len(data)==49
        assert all("privileged" not in row for row in data)
        return dict(mass_kg=None,status="insufficient_torque_sensitivity")
    monkeypatch.setattr(study,"estimate",fit)
    assert study.refit(None,trace,expected)["mass_kg"] is None
    with pytest.raises(ValueError,match="tick"):
        study.refit(None,trace+trace[-1:],expected)
    trace[-1]["applied_nm"][0] += .001
    with pytest.raises(ValueError,match="differs"):
        study.refit(None,trace,expected)


def test_scheduled_updates_cannot_collide():
    with pytest.raises(ValueError,match="precede"):
        study.replay(None,dict(waypoints=[dict(q_rad=[0.]*6)]*2),5,10.,
                     plant_substeps=1,observation_delay_updates=1,early_payload_update=(4,lambda _: .5),
                     terminal_hold_updates=1,hold_mass_estimator=lambda _: .5)


def test_control_digest(monkeypatch):
    monkeypatch.setattr(study,"HOLD_SHA256","invalid")
    with pytest.raises(ValueError,match="digest"):
        study.control("candidate")
