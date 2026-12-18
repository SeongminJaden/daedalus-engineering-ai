import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as replay
from projects.manipulator.embodiment_predictor import predict


def test_heavier_plant_and_nominal_model_on_separate_paths(monkeypatch):
    _,_,arm,design = next(replay.qualified_designs())
    checks = []
    def terms(q,v,mass):
        m,g,c = replay.point_terms(arm,q,v,mass,replay.COM)
        return replay.mass_matrix(arm,q,2700.)+m,replay.inverse_dynamics(arm,q,v,np.zeros(6),2700.)+g+c
    def inspect(q,v,tau,dt,controller_terms):
        probe_v = np.linspace(-.3,.2,6)
        m,bias = controller_terms(q,probe_v)
        expected_m,expected_bias = terms(q,probe_v,.5)
        np.testing.assert_allclose(m,expected_m,atol=1e-13)
        np.testing.assert_allclose(bias,expected_bias,atol=1e-13)
        checks.append(True)
        return predict(q,v,tau,dt,controller_terms)
    def two_updates(actual):
        steps = []
        def stop(self,q,tol):
            steps.append(q.copy())
            return len(steps)<4
        monkeypatch.setattr(type(arm),"within_limits",stop)
        return replay.replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                             predictor=inspect,actual_payload_kg=actual)["control_trace"]
    heavy = two_updates(.55)
    nominal = two_updates(.5)
    assert len(checks)==2
    np.testing.assert_array_equal(heavy[0]["applied_nm"],nominal[0]["applied_nm"])
    np.testing.assert_array_equal(heavy[1]["applied_nm"],nominal[1]["applied_nm"])
    assert np.linalg.norm(np.subtract(heavy[0]["q_rad"],nominal[0]["q_rad"]))>1e-6
    q,v = np.array(design["waypoints"][0]["q_rad"]),np.zeros(6)
    for interval in heavy:
        def acceleration(q,v):
            m,bias = terms(q,v,.55)
            return np.linalg.solve(m,np.array(interval["applied_nm"])-bias)
        for _ in range(2):
            q,v = replay.rk4_step(q,v,1/192,acceleration(q,v),acceleration)
        np.testing.assert_allclose(q,interval["q_rad"],atol=1e-13,rtol=0)


@pytest.mark.parametrize("mass",[-.1,np.nan,np.inf])
def test_invalid_actual_mass(mass):
    with pytest.raises(ValueError,match="finite and nonnegative"):
        replay.replay(None,None,16,10.,actual_payload_kg=mass)
