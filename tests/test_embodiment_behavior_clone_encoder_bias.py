import json
from pathlib import Path
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_encoder_bias as model


def test_archive_and_control_order():
    result=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-encoder-bias-v1.json"
    assert result==json.loads(path.read_text())
    for name,radius in (("2mm",.195257),("3mm",.304288)):
        c=result["cases"][name]
        w=c["fixed_bias_search"]
        assert w["status"]=="overlap" and w["minimum_tested_witness_radius_deg"]==radius
        assert c["inherited_sufficient_radius_deg"]<c["independent_witness_radius_deg"]<radius
        assert w["iterations"][0]["max_difference_nm"]>.002


def test_physical_nonlinear_replay():
    result=model.study()
    access=model.independent.shared.uncertainty.angles.PAIR.envelope.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for c in result["cases"].values():
        w=c["fixed_bias_search"]
        for m in w["models"]:
            arm=access.tare.beam.section_arm(original,(50,70,m["wall_mm"]))
            bias=np.array(m["true_minus_reported_rad"])
            assert np.max(np.abs(np.rad2deg(bias)))<=w["minimum_tested_witness_radius_deg"]
            assert .2<=m["mass_kg"]<=.3 and np.max(np.abs(m["center_tool_m"]))<=.1
            pred=[]
            for q in np.array(w["reported_angles_rad"])+bias:
                assert arm.within_limits(q,tol=0)
                fk=forward_kinematics(arm,q)
                jac=position_jacobian(arm,q,point_world=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"])
                pred.extend((joint_torques(arm,q,access.loaded.model.source.DENSITY)-jac.T@(m["mass_kg"]*gravity_vector()))[1:3])
            np.testing.assert_allclose(pred,m["torque_nm"],rtol=0,atol=1e-12)
            assert np.max(abs(np.subtract(pred,w["common_corrected_nm"])))<.001
