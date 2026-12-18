import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
from projects.manipulator.embodiment_fixture_slope_load import DENSITY, ROOT, analyze, frozen_arms


def test_stationary_payload_against_static_jacobian():
    from physics.dynamics.equations import gravity_torques
    _,_,arm=next(iter(frozen_arms()))
    p=np.linspace(-.2,.3,6)
    q=np.tile(p,(3,1))
    c=[.04,.02,0.]
    mass=.55
    control=dict(sites=4,joints=[dict(joint=j.name,min_q_rad=x,max_q_rad=x,speed_rad_s=0.,
                                       acceleration_rad_s2=0.) for j,x in zip(arm.actuated_joints(),p)])
    report=analyze(arm,q,[0.,1.,2.],np.zeros_like(q),mass,c,[1e-8]*6,1,control)
    point=transform_point(forward_kinematics(arm,p).tool,c)
    tau=gravity_torques(arm,p,DENSITY)-position_jacobian(arm,p,point_world=point).T@(mass*gravity_vector())
    np.testing.assert_allclose([r["signed_peak_nm"] for r in report["joint_peaks"]],tau)
    assert not report["passes"]
    assert report["internal_knots"][0]["torque_jump_nm"]==[0.]*6


def test_two_sided_jump_archive():
    cells=json.loads((ROOT/"embodiment-fixture-slope-load-v1.json").read_bytes())["cases"]
    assert len(cells)==8
    for cell in cells:
        for mode in ("finite_difference","task_jacobian"):
            report=cell[mode]
            assert report["sites"]==108 and report["passes"]
            assert len(report["internal_knots"])==11
            for knot in report["internal_knots"]:
                np.testing.assert_allclose(np.subtract(knot["right_torque_nm"],knot["left_torque_nm"]),
                                           knot["torque_jump_nm"],atol=1e-15)
                assert knot["inertia_residual_nm"]<1e-10
