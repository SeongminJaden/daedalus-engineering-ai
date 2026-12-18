import json
from types import SimpleNamespace

import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_slope_tracking as tracking
from projects.manipulator.embodiment_fixture_live_mass import estimate_delayed


@pytest.mark.parametrize("fitted,expected",[(.72,.72),(None,.5)])
def test_delayed_update_precedes_predictor_and_keeps_actual_plant(monkeypatch,fitted,expected):
    masses=[]
    calls=[]
    def points(arm,q,v,mass,com):
        masses.append(mass)
        return np.zeros((1,1)),np.zeros(1),np.zeros(1)
    def estimate(arm,history):
        assert len(history)==2 and history[-1]["end_s"]==.25
        assert set(history[-1])=={"start_s","end_s","q_rad","qd_rad_s","applied_nm"}
        assert history[-1]["applied_nm"]==[1.] and history[0]["applied_nm"] is None
        np.testing.assert_allclose(history[-1]["q_rad"],[.03125])
        calls.append(len(masses))
        return {"mass_kg":fitted}
    monkeypatch.setattr(tracking,"point_terms",points)
    monkeypatch.setattr(tracking,"mass_matrix",lambda *args:np.eye(1))
    monkeypatch.setattr(tracking,"inverse_dynamics",lambda *args:np.zeros(1))
    monkeypatch.setattr(tracking,"forward_kinematics",lambda arm,q:SimpleNamespace(tool_position=lambda:q))
    arm=SimpleNamespace(dof=1,within_limits=lambda q,tol:True)
    spec=dict(reference=dict(transfer_s=.75),controller=dict(hz=4,plant_rk4_hz=8,nominal_payload_kg=.5,
              known_payload_center_tool_m=[0.]*3,gain_kp=0.,gain_kd=0.),qualification=dict(output_limits_nm=[1.]),
              evaluator_only=dict(physical_payload_kg=.55))
    tracking.simulate(arm,lambda t,nu=0:np.array([2. if nu==2 else 0.]),spec,early_fit=(1,estimate))
    assert calls==[22]
    assert masses[calls[0]:]==[expected]*5+[.55]*8


def test_real_estimator_excludes_future_and_archive_matches_control():
    with pytest.raises(ValueError):
        estimate_delayed(None,[{}]*50)
    data=json.loads((tracking.ROOT/"embodiment-fixture-live-mass-v1.json").read_bytes())
    fit=data["with_update"]["fit"]
    assert fit["update_index"]==49 and fit["update_s"]>data["latest_observation_s"]
    assert data["no_update"]["design_sha256"]==data["with_update"]["design_sha256"]
    assert data["with_update"]["transfer_samples"]==97
