import json
import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_hold_refit as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_exclude_future_state_unbounded_torque_and_truth():
    rows=[dict(start_s=(i-1)/96,end_s=i/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,applied_nm=[0.]*6) for i in range(143,192)]
    for bad in (dict(rows[-1],end_s=2.),dict(rows[-1],mass_kg=.55),dict(rows[-1],applied_nm=[11.]*6)):
        with pytest.raises(ValueError):
            study.hold_fit(None,rows[:-1]+[bad])


def test_observed_window_and_signed_transfer():
    d=json.loads((ROOT/"embodiment-fixture-hold-refit-v1.json").read_bytes())
    refit=d["refit"]
    assert d["prior"]["fit"]==refit["fit"]
    assert d["prior"]["at_2s"]==refit["at_2s"]
    assert refit["hold_fit"]["first_sample_s"]==pytest.approx(143/96)
    assert refit["hold_fit"]["last_sample_s"]==pytest.approx(191/96)
    assert refit["hold_fit"]["intervals"]==48 and not d["included_in_policy_scores"]


def test_unavailable_second_fit_retains_previous_mass_and_skips_latest_state(monkeypatch):
    from types import SimpleNamespace
    from projects.manipulator import embodiment_fixture_slope_tracking as tracking
    monkeypatch.setattr(tracking,"point_terms",lambda a,p,v,m,c:(np.zeros((1,1)),np.array([m]),np.zeros(1)))
    monkeypatch.setattr(tracking,"mass_matrix",lambda *args:np.eye(1))
    monkeypatch.setattr(tracking,"inverse_dynamics",lambda *args:np.zeros(1))
    monkeypatch.setattr(tracking,"forward_kinematics",lambda a,q:SimpleNamespace(tool_position=lambda:q))
    spec=dict(reference=dict(transfer_s=50/96,hold_s=2/96),evaluator_only=dict(physical_payload_kg=.55),
              controller=dict(hz=96,plant_rk4_hz=192,nominal_payload_kg=.5,known_payload_center_tool_m=[0.]*3,
                              gain_kp=36.,gain_kd=12.),qualification=dict(output_limits_nm=[10.]))
    arm=SimpleNamespace(dof=1,within_limits=lambda q,tol:True)
    def missing(arm,rows):
        assert len(rows)==49 and rows[-1]["end_s"]==pytest.approx(49/96)
        return dict(status="unassessed",mass_kg=None)
    kw=dict(include_hold=True,early_fit=(1,lambda arm,history:dict(status="ok",mass_kg=.54)))
    control=tracking.simulate(arm,lambda t,nu=0:np.zeros(1),spec,**kw)
    result=tracking.simulate(arm,lambda t,nu=0:np.zeros(1),spec,**kw,hold_fit=missing)
    assert result.pop("hold_fit")["mass_kg"] is None
    assert result==control
