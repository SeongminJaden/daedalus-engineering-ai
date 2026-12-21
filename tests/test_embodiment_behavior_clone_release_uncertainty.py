import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_release_uncertainty as model


def test_source_and_bounds():
    j=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-release-uncertainty-v1.json"
    assert j==json.loads(path.read_text())
    parent=model.angles.PAIR.envelope.fb.dynamics.load(*model.SOURCE)
    for name,degrees in (("2mm",.05),("3mm",.1)):
        r=j["cases"][name]
        w=r["witness"]
        assert r["exact_control"]["margin_nm"]==parent["actual"][name]["margin_nm"]>0
        assert w["nominal_q_rad"]==parent["actual"][name]["q_rad"]
        assert w["ambiguity_witness_bound_deg"]==degrees
        q=np.array(w["actual_q_rad"])
        lo,hi=np.array(w["joint_limits_rad"]).T
        assert np.all((lo<=q)&(q<=hi))
        assert np.max(np.rad2deg(abs(q-w["nominal_q_rad"])))<=degrees+1e-12
        assert w["trials"][-2]["minimax_upper_nm"]>j["overlap_threshold_nm"]
        assert w["trials"][-1]["minimax_upper_nm"]<j["overlap_threshold_nm"]


def test_common_readings_from_one_physical_load_per_hypothesis():
    j=model.study()
    access=model.angles.PAIR.envelope.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for case in j["cases"].values():
        w=case["witness"]
        for m in w["models"]:
            arm=access.tare.beam.section_arm(original,(50,70,m["wall_mm"]))
            mass=m["mass_kg"]
            center=m["center_tool_m"]
            assert .2<=mass<=.3 and max(np.abs(center))<=.1
            ideal=[]
            for q in w["actual_q_rad"]:
                fk=forward_kinematics(arm,q)
                jac=position_jacobian(arm,q,point_world=fk.tool_position()+fk.tool[:3,:3]@center)
                tau=joint_torques(arm,q,access.loaded.model.source.DENSITY)-jac.T@(mass*gravity_vector())
                ideal.extend(tau[1:3])
            np.testing.assert_allclose(ideal,m["ideal_nm"],rtol=0,atol=1e-12)
            assert max(abs(np.subtract(ideal,w["common_offset_corrected_readings_nm"])))<=.001
