import numpy as np
import pytest
from projects.manipulator import embodiment_arch_force_ball as f


def test_signed_witness_and_no_leverage():
    jac=[[.2,0],[0,0],[0,0]]
    result=f.ball(jac,[-2,0],[3,3])
    assert result["radius_n"]==5 and result["limiting_direction_base"]==[-1.,0.,0.]
    assert f.ball(jac,[-4,0],[3,3])["radius_n"] is None
    assert f.ball(np.zeros((3,2)),[0,0],[3,3])["status"]=="no_joint_torque_bound"


def test_virtual_work_with_fk_differences_at_limiting_force():
    from core.assembly import forward_kinematics
    from physics.dynamics.equations import gravity_torques
    data=f.study()
    ref,thin=f.origin.prior.arms()
    for case in data["cases"]:
        arm=thin if case["wall_mm"]==2 else f.origin.prior.dyn.arch.wall.section_arm(ref,(50,70,3))
        for s in case["samples"]:
            q=np.array(s["q_rad"]); h=1e-6
            xyz=lambda x:forward_kinematics(arm,x).tool_position()
            jac=np.column_stack([(xyz(q+e*h)-xyz(q-e*h))/(2*h) for e in np.eye(len(q))])
            force=s["radius_n"]*np.array(s["limiting_direction_base"])
            g=gravity_torques(arm,q,2700.)
            assert max(abs(g+jac.T@force))==pytest.approx(10.,abs=1e-7)
            assert max(abs(g+jac.T@(1.001*force)))>10.
