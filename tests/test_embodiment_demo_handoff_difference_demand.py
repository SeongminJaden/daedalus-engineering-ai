import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from physics.dynamics.equations import mass_matrix,coriolis_matrix,gravity_torques
from projects.manipulator import embodiment_demo_handoff_difference_demand as study

prior = study.contract.grid.repair.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-difference-demand-v1.json"


def test_exact_regeneration_without_servo_or_integration(monkeypatch):
    from projects.manipulator import embodiment_development_payload_feedback as feedback
    def forbidden(*args,**kwargs):
        pytest.fail("Inverse-dynamics demand must not execute a servo or integrate a plant")
    monkeypatch.setattr(feedback,"simulate",forbidden)
    monkeypatch.setattr(feedback.plant.fb,"midpoint_step",forbidden)
    data = study.study()
    assert (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==ARCHIVE.read_bytes()
    for branch in data["branches"].values():
        assert [r["tick"] for r in branch["rows"]]==list(range(6,28))
        tau = np.array([r["torque_nm"] for r in branch["rows"]])
        np.testing.assert_allclose(branch["sample_rms_by_joint_nm"],np.linalg.norm(tau,axis=0)/np.sqrt(22))
        np.testing.assert_allclose(branch["peak_abs_by_joint_nm"],np.abs(tau).max(axis=0))


def test_independent_local_polynomial_and_torque_witnesses():
    d = json.loads(ARCHIVE.read_bytes())
    for b in d["branches"].values():
        rows = b["rows"]
        for i in (0,13,21):
            r = rows[i]
            start = max(0,min(i-1,len(rows)-3))
            local = rows[start:start+3]
            times = np.array([s["time_s"]-r["time_s"] for s in local])
            q,v,half_a = np.linalg.solve(np.stack([times**0,times,times**2],axis=1),[s["q_rad"] for s in local])
            np.testing.assert_allclose(r["qd_rad_s"],v,atol=1e-12)
            np.testing.assert_allclose(r["qdd_rad_s2"],2*half_a,atol=1e-12)
            for j,h in enumerate(d["model_order_height_mm"]):
                arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
                arm.link("base_column").genome.section.outer_height_m=h/1000
                # Use exact archived q for the numerical mass derivative's stencil.
                q = np.array(r["q_rad"])
                expected = mass_matrix(arm,q,2700.)@(2*half_a)+coriolis_matrix(arm,q,v,2700.)@v+gravity_torques(arm,q,2700.)
                np.testing.assert_allclose(r["torque_nm"][j],expected,atol=1e-9,rtol=0)


def test_geometry_and_root_yaw_matrix_change_on_all_knots():
    d = json.loads(ARCHIVE.read_bytes())
    arms = [prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02) for _ in range(2)]
    arms[1].link("base_column").genome.section.outer_height_m=.15
    for name,b in d["branches"].items():
        for r in b["rows"]:
            q = r["q_rad"]
            f,g = (forward_kinematics(arm,q) for arm in arms)
            assert all(np.array_equal(t,g.link_transforms[n]) for n,t in f.link_transforms.items())
            m,n = (mass_matrix(arm,q,2700.) for arm in arms)
            assert np.argwhere(n!=m).tolist()==[[0,0]]
            assert r["predicted_yaw_delta_nm"]==pytest.approx((n-m)[0,0]*r["qdd_rad_s2"][0])
    with pytest.raises(ValueError,match="clock"):
        study.derivatives(np.zeros((3,6)),[0,.05,.101])
