import numpy as np
from scipy.integrate import solve_ivp

from projects.manipulator import embodiment_path_replay as model
from projects.manipulator.embodiment_convergence import compare


def test_rk4_order_for_known_oscillator():
    def error(n):
        q,v = 1.,0.
        for _ in range(n):
            q,v = model.rk4_step(q,v,1./n,-q,lambda x,y:-x)
        return np.linalg.norm([q-np.cos(1.),v+np.sin(1.)])
    assert 15 < error(4)/error(8) < 17


def test_loaded_held_torque_against_independent_integrator(monkeypatch):
    _,_,arm,design = next(model.qualified_designs())
    def first_update(n):
        observed = []
        def stop(self, q, tol):
            observed.append(q.copy())
            return len(observed) < n
        monkeypatch.setattr(type(arm),"within_limits",stop)
        return model.replay(arm,design,8,10.,plant_substeps=n,integrator="rk4")
    coarse,fine = (first_update(n) for n in (1,2))
    coarse_update, = coarse["control_trace"]
    fine_update, = fine["control_trace"]
    assert coarse_update["applied_nm"] == fine_update["applied_nm"]
    tau = np.array(coarse_update["applied_nm"])
    def derivative(t,state):
        q,v = state[:6],state[6:]
        m,g,c = model.point_terms(arm,q,v,.5,model.COM)
        inertia = model.mass_matrix(arm,q,2700.)+m
        bias = model.inverse_dynamics(arm,q,v,np.zeros(6),2700.)+g+c
        return np.r_[v,np.linalg.solve(inertia,tau-bias)]
    actual = solve_ivp(derivative,(0.,1./48),np.r_[design["waypoints"][0]["q_rad"],np.zeros(6)],
                       method="DOP853",atol=1e-12,rtol=1e-11)
    assert actual.success
    errors = [np.linalg.norm(np.r_[run["final_q_rad"],run["final_qd_rad_s"]]-actual.y[:,-1])
              for run in (coarse,fine)]
    assert errors[1] < errors[0]/8
    np.testing.assert_allclose(fine["final_q_rad"],actual.y[:6,-1],rtol=0,atol=1e-7)
    np.testing.assert_allclose(fine["final_qd_rad_s"],actual.y[6:,-1],rtol=0,atol=1e-6)
    assert compare(coarse,fine)["common_sampled_ends"] == 1
