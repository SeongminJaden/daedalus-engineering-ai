import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as model


def test_mass_update_obeys_boundary_and_changes_both_models(monkeypatch):
    _,_,arm,design = next(model.qualified_designs())
    monkeypatch.setattr(model,"mass_matrix",lambda *args:np.eye(6))
    monkeypatch.setattr(model,"inverse_dynamics",lambda *args:np.zeros(6))
    monkeypatch.setattr(model,"point_terms",lambda arm,q,v,m,com:
                        (np.zeros((6,6)),np.full(6,m),np.zeros(6)))
    observed = []
    def predictor(q,v,tau,dt,terms):
        _,g = terms(q,v)
        a = tau-g
        predicted = q+v*dt+.5*a*dt**2, v+a*dt
        observed.append((g.copy(),predicted))
        return predicted
    common = dict(plant_substeps=1,observation_delay_updates=1,predictor=predictor,
                  actual_payload_kg=.55,terminal_hold_updates=2)
    control = model.replay(arm,design,4,10.,**common)["control_trace"]
    observed.clear()
    updated = model.replay(arm,design,4,10.,hold_model_payload_kg=.55,**common)["control_trace"]
    # The first 48 intervals are the same physical trajectory and output history.
    for a,b in zip(control[:48],updated[:48]):
        assert a==b
    assert all(np.all(g==.5) for g,_ in observed[:47])
    assert all(np.all(g==.55) for g,_ in observed[47:])
    sensed_q,sensed_v = observed[47][1]
    goal = np.array(design["waypoints"][-1]["q_rad"])
    requested = np.clip(36*(goal-sensed_q)-12*sensed_v+.55,-10.,10.)
    np.testing.assert_allclose(updated[48]["applied_nm"],requested)
    assert not np.allclose(control[48]["applied_nm"],updated[48]["applied_nm"])


@pytest.mark.parametrize("updates,mass",[(0,.55),(1,-.01),(1,float("inf")),(1,float("nan"))])
def test_reject_invalid_hold_update(updates,mass):
    with pytest.raises(ValueError,match="Hold model payload"):
        model.replay(None,None,4,10.,terminal_hold_updates=updates,hold_model_payload_kg=mass)
