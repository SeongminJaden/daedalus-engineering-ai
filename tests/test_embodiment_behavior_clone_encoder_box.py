import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_encoder_box as model


def test_guarantee_and_archived_controls():
    j=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-encoder-box-v1.json"
    assert j==json.loads(path.read_text())
    for name,radius in (("2mm",.001057),("3mm",.001645)):
        r=j["cases"][name]
        assert r["certified_radius_deg"]==radius<r["shared_angle_control"]["certified_inclusive_per_joint_deg"]
        rate=r["projected_rate_nm_per_rad"]
        assert r["exact_margin_nm"]-1e-12-rate*math.radians(radius)>0
        assert r["exact_margin_nm"]-1e-12-rate*math.radians(radius+1e-6)<0
        assert radius<r["overlap"]["witness_radius_deg"]<r["shared_angle_control"]["ambiguity_witness_per_joint_deg"]


def test_distinct_physical_witnesses_share_encoder_and_torque_readings():
    j=model.study()
    access=model.shared.uncertainty.angles.PAIR.envelope.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for r in j["cases"].values():
        w=r["overlap"]
        assert w["models"][0]["true_angles_rad"]!=w["models"][1]["true_angles_rad"]
        for m in w["models"]:
            arm=access.tare.beam.section_arm(original,(50,70,m["wall_mm"]))
            qmat=np.array(m["true_angles_rad"])
            assert np.max(np.rad2deg(abs(qmat-w["reported_angles_rad"])))<=w["witness_radius_deg"]
            assert .2<=m["mass_kg"]<=.3 and max(np.abs(m["center_tool_m"]))<=.1
            pred=[]
            for q in qmat:
                assert arm.within_limits(q,tol=0)
                fk=forward_kinematics(arm,q)
                jac=position_jacobian(arm,q,point_world=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"])
                pred.extend((joint_torques(arm,q,access.loaded.model.source.DENSITY)-jac.T@(m["mass_kg"]*gravity_vector()))[1:3])
            np.testing.assert_allclose(pred,m["torque_nm"],atol=1e-12,rtol=0)
            assert max(abs(np.subtract(pred,w["common_corrected_nm"])))<=.001
