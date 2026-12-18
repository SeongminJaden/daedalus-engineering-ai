import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as model
from projects.manipulator import embodiment_payload_estimate as sizing


def test_known_slope_fit_and_unidentifiable_data(monkeypatch):
    samples = [dict(start_s=i/96,end_s=(i+1)/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                    applied_nm=[1.7]*6) for i in range(25)]
    monkeypatch.setattr(sizing,"inverse_dynamics",lambda *args:np.ones(6))
    def terms(slope):
        return lambda *args:(np.zeros((6,6)),np.full(6,slope),np.zeros(6))
    monkeypatch.setattr(sizing,"point_terms",terms(2.))
    assert sizing.estimate(None,samples)["mass_kg"]==pytest.approx(.35)
    monkeypatch.setattr(sizing,"point_terms",terms(0.))
    assert sizing.estimate(None,samples)["status"]=="insufficient_torque_sensitivity"
    assert sizing.estimate(None,samples[:-1])["status"]=="insufficient_history"


def test_fit_sees_only_delivered_measurements_and_applied_torque(monkeypatch):
    _,_,arm,design = next(model.qualified_designs())
    monkeypatch.setattr(model,"mass_matrix",lambda *args:np.eye(6))
    monkeypatch.setattr(model,"inverse_dynamics",lambda *args:np.zeros(6))
    monkeypatch.setattr(model,"point_terms",lambda *args:(np.zeros((6,6)),np.zeros(6),np.zeros(6)))
    available = []
    def fit(history):
        available.extend(history)
        return .4
    output = model.replay(arm,design,4,.02,plant_substeps=1,observation_delay_updates=1,
                          terminal_hold_updates=2,hold_mass_estimator=fit)
    assert len(available)==47
    assert available[-1]["end_s"]==pytest.approx(2.-1/24)
    assert available==output["control_trace"][:47]
    assert any(abs(row["applied_nm"][1])==.02 for row in available)
    assert output["control_trace"][47]["end_s"]==2.
