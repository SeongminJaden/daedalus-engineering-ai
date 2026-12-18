import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as plant
from projects.manipulator.embodiment_predictor import predict


def test_prediction_uses_held_torque_and_supplied_state():
    q,v = np.array([.2]),np.array([-.3])
    def terms(q,v):
        return np.array([[2.]]),np.array([1.])
    predicted_q,predicted_v = predict(q,v,np.array([5.]),.1,terms)
    np.testing.assert_allclose(predicted_q, q+v*.1+.01)
    np.testing.assert_allclose(predicted_v, v+.2)


def test_unobserved_plant_perturbation_cannot_change_next_command(monkeypatch):
    _,_,arm,design = next(plant.qualified_designs())
    original = plant.rk4_step
    def simulate(disturb):
        calls,inputs = [],[]
        def step(*args):
            q,v = original(*args)
            if not calls:
                v[1] += disturb
            calls.append(q.copy())
            return q,v
        def recorder(q,v,torque,dt,terms):
            inputs.append((q.copy(),v.copy(),torque.copy()))
            return predict(q,v,torque,dt,terms)
        monkeypatch.setattr(plant,"rk4_step",step)
        monkeypatch.setattr(type(arm),"within_limits",lambda self,q,tol:len(calls)<6)
        run = plant.replay(arm,design,16,2.,plant_substeps=2,integrator="rk4",
                           observation_delay_updates=1,predictor=recorder)
        return run["control_trace"],inputs
    normal,inputs = simulate(0.)
    perturbed,_ = simulate(.1)
    assert len(inputs)==2  # No fictitious torque at startup.
    np.testing.assert_array_equal(inputs[0][0],design["waypoints"][0]["q_rad"])
    np.testing.assert_array_equal(inputs[0][1],np.zeros(6))
    np.testing.assert_array_equal(inputs[0][2],normal[0]["applied_nm"])
    assert abs(inputs[0][2][1])==2.
    assert not np.allclose(normal[0]["q_rad"],perturbed[0]["q_rad"])
    for i in (0,1):
        np.testing.assert_array_equal(normal[i]["applied_nm"],perturbed[i]["applied_nm"])
    assert not np.allclose(normal[2]["applied_nm"],perturbed[2]["applied_nm"])


def test_predictor_requires_delayed_measurement():
    with pytest.raises(ValueError,match="requires one delayed"):
        plant.replay(None,None,16,10.,predictor=predict)
