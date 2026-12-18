import numpy as np

from projects.manipulator import embodiment_fixture_wrench as w


def test_acceleration_and_speed_appear_with_correct_parity():
    _,_,arm=next(w.frozen_arms())
    q=np.linspace(-.3,.35,arm.dof)
    v=np.linspace(-.2,.6,arm.dof)
    a=np.linspace(.8,-.4,arm.dof)
    com=[.04,.02,0.]
    rows=[w.wrench(arm,q,x,y,.55,com) for x,y in [(v,a),(-v,a),(v,-a),(v,np.zeros(6)),
                                                     (np.zeros(6),np.zeros(6))]]
    for k in ("inertial_force_n","inertial_moment_nm"):
        np.testing.assert_allclose(rows[0][k],rows[1][k],atol=1e-14)
        np.testing.assert_allclose(np.mean([rows[0][k],rows[2][k]],axis=0),rows[3][k],atol=1e-14)
        np.testing.assert_allclose(rows[4][k],0.)
        assert np.linalg.norm(rows[3][k])>1e-4


def test_spin_acceleration_carries_distal_link_own_inertia():
    _,_,arm=next(w.frozen_arms())
    q=np.zeros(6)
    still=w.wrench(arm,q,q,q,0.,[0.,0.,0.])
    accel=q.copy()
    accel[-1]=1.
    row=w.wrench(arm,q,q,accel,0.,[0.,0.,0.])
    from physics.dynamics.inertia import link_inertia
    expected=-link_inertia(arm.link("tool_flange"),w.DENSITY)[0,0]
    np.testing.assert_allclose(row["inertial_force_n"],0.,atol=1e-15)
    np.testing.assert_allclose(row["inertial_moment_nm"],[expected,0.,0.],atol=1e-15)
    assert still["inertial_moment_nm"]==[0.,0.,0.]
