import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as model
from projects.manipulator import embodiment_terminal_hold as hold


def test_continuous_transition_uses_prior_command_and_observation(monkeypatch):
    _,_,arm,design = next(model.qualified_designs())
    # Unit-inertia joint plant isolates boundary command and observation bookkeeping.
    monkeypatch.setattr(model,"point_terms",lambda *args:(np.zeros((6,6)),np.zeros(6),np.zeros(6)))
    monkeypatch.setattr(model,"mass_matrix",lambda *args:np.eye(6))
    monkeypatch.setattr(model,"inverse_dynamics",lambda *args:np.zeros(6))
    recorded = []
    def predictor(q,v,applied,dt,terms):
        recorded.append((q.copy(),v.copy(),applied.copy()))
        return q+v*dt+.5*applied*dt**2,v+dt*applied
    common = dict(plant_substeps=1,observation_delay_updates=1,predictor=predictor)
    original = model.replay(arm,design,4,10.,**common)["control_trace"]
    recorded.clear()
    prolonged = model.replay(arm,design,4,10.,terminal_hold_updates=2,**common)["control_trace"]
    assert len(prolonged)==len(original)+2
    for a,b in zip(original,prolonged):
        np.testing.assert_array_equal(a["q_rad"],b["q_rad"])
        np.testing.assert_array_equal(a["applied_nm"],b["applied_nm"])
    i = len(original)
    q,v,applied = recorded[i-1]
    np.testing.assert_array_equal(q,prolonged[i-2]["q_rad"])
    np.testing.assert_array_equal(v,prolonged[i-2]["qd_rad_s"])
    np.testing.assert_array_equal(applied,prolonged[i-1]["applied_nm"])
    goal = np.array(design["waypoints"][-1]["q_rad"])
    sensed_q, sensed_v = predictor(q,v,applied,2./i,None)
    np.testing.assert_allclose(prolonged[i]["applied_nm"],np.clip(36*(goal-sensed_q)-12*sensed_v,-10.,10.))


def test_no_terminal_metrics_for_truncation_before_hold():
    _,_,arm,design = next(model.qualified_designs())
    run = dict(control_trace=[],elapsed_s=.25,status="sampled_joint_travel_violation",stop_joints=["j2_shoulder"])
    result = hold.hold_summary(arm,design,run,{})
    assert result["hold_updates"]==0 and result["at_3s"] is None


@pytest.mark.parametrize("invalid",[-1,.5,True])
def test_invalid_hold(invalid):
    with pytest.raises(ValueError,match="nonnegative integer"):
        model.replay(None,None,16,10.,terminal_hold_updates=invalid)
