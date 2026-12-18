import json
import numpy as np
import pytest

from physics.dynamics.equations import mass_matrix
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_forward import ROOT,SEED,hold,study


def test_archived_frozen_equilibrium_and_saturated_control():
    result=study()
    archived=json.loads((ROOT/"embodiment-forward-v1.json").read_bytes())
    for row,old in zip(result["cases"],archived["cases"],strict=True):
        assert row["design_sha256"]==old["design_sha256"] and row["within_sampled_joint_limits"]
        assert row["final_tool_position_error_m"]==pytest.approx(old["final_tool_position_error_m"],abs=1e-10)
        if row["condition"]=="equilibrium":
            assert row["final_qd_rad_s"]==pytest.approx([0.]*6,abs=1e-12)
            assert row["final_q_rad"]==pytest.approx(SEED,abs=1e-12)
        else:
            assert row["saturated_steps_by_joint"]==[0,20,0,0,0,0]
            assert row["final_tool_position_error_m"]>.04


def test_first_acceleration_replays_saturation_imbalance():
    arm=build_arm()
    step=hold(arm,[10,2,10,10,10,10],steps=1)["first_step"]
    assert mass_matrix(arm,SEED,2700.) @ step["qdd_rad_s2"]==pytest.approx(
        np.array(step["applied_nm"])-step["requested_nm"],abs=1e-11)
    with pytest.raises(ValueError):
        hold(arm,[10.]*6,dt=.1)


def test_point_payload_independent_fk_derivatives():
    from core.assembly import forward_kinematics,gravity_vector,transform_point
    from projects.manipulator.embodiment_forward import point_terms
    arm=build_arm()
    q=np.array(SEED)
    v=np.array([.4,-.3,.2,.25,-.2,.13])
    com=(.04,.02,0.)
    def position(angles):
        return transform_point(forward_kinematics(arm,angles).tool,com)
    eps=1e-5
    jac=np.column_stack([(position(q+e*eps)-position(q-e*eps))/(2*eps) for e in np.eye(6)])
    mass,gravity,velocity=point_terms(arm,q,v,.5,com)
    assert gravity==pytest.approx(-.5*jac.T@gravity_vector(),abs=1e-9)
    assert mass==pytest.approx(.5*jac.T@jac,abs=1e-10)
    h=.001
    point_acc=(position(q+h*v)-2*position(q)+position(q-h*v))/h**2
    assert velocity==pytest.approx(.5*jac.T@point_acc,abs=1e-8)


def test_loaded_archive_and_equilibrium():
    report=study(payload_kg=.5,com=(.04,.02,0.))
    archived=json.loads((ROOT/"embodiment-loaded-v1.json").read_bytes())
    for row,expected in zip(report["cases"],archived["cases"],strict=True):
        assert row["final_tool_position_error_m"]==pytest.approx(expected["final_tool_position_error_m"],abs=1e-9)
        assert (row["final_tool_position_error_m"]==0)==(row["condition"]=="equilibrium")
