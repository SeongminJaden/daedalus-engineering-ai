import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as model


def test_delayed_controller_keeps_current_goal_and_plant(monkeypatch):
    _,_,arm,design = next(model.qualified_designs())
    def first_two_commands(delay):
        observed = []
        def stop(self,q,tol):
            observed.append(q.copy())
            return len(observed)<4
        monkeypatch.setattr(type(arm),"within_limits",stop)
        return model.replay(arm,design,16,10.,integrator="rk4",plant_substeps=2,
                            observation_delay_updates=delay)["control_trace"]
    delayed = first_two_commands(1)
    current = first_two_commands(0)
    assert [r["observation_timestamp_s"] for r in delayed] == [-1/96,0.]
    assert delayed[0]["applied_nm"] == current[0]["applied_nm"]
    assert delayed[0]["q_rad"] == current[0]["q_rad"]
    knots = np.array([r["q_rad"] for r in design["waypoints"]])
    q0,v0 = knots[0],np.zeros(6)
    h = 1/192
    def terms(q,v):
        m,g,c = model.point_terms(arm,q,v,.5,model.COM)
        return model.mass_matrix(arm,q,2700.)+m, model.inverse_dynamics(arm,q,v,np.zeros(6),2700.)+g+c
    _,_,goal,goal_v,goal_a = next(s for s in model.segment_samples(knots,np.linspace(0.,2.,13),32)
                                 if s[0]==0 and s[1]==2)
    m,bias = terms(q0,v0)
    expected = np.clip(m@(goal_a+36*(goal-q0)+12*(goal_v-v0))+bias,-10.,10.)
    np.testing.assert_allclose(delayed[1]["applied_nm"], expected, atol=1e-13)
    assert not np.allclose(current[1]["applied_nm"],expected)
    # Replay both commands using current physical state at every RK4 stage.
    q,v = q0.copy(),v0.copy()
    for command in delayed:
        def acceleration(q,v):
            m,b = terms(q,v)
            return np.linalg.solve(m,np.array(command["applied_nm"])-b)
        for _ in range(2):
            q,v = model.rk4_step(q,v,h,acceleration(q,v),acceleration)
        np.testing.assert_allclose(command["q_rad"],q,rtol=0,atol=1e-14)


@pytest.mark.parametrize("invalid", [-1, 2, .5, True])
def test_invalid_observation_delay(invalid):
    with pytest.raises(ValueError,match="Observation delay"):
        model.replay(None,None,16,10.,observation_delay_updates=invalid)
