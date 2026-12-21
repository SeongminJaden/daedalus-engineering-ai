import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_matched_bias as model


def test_matched_comparison_reproduces_archive():
    j=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-matched-bias-v1.json"
    assert j==json.loads(path.read_text())
    for name,magnitude in (("2mm",.006174),("3mm",.008978)):
        r=j["cases"][name]
        assert r["fixed"]["iterations"][0]==r["pose_dependent"]["iterations"][0]
        assert r["inherited_sufficient_radius_deg"]<magnitude<r["earlier_frozen_load_pose_dependent_deg"]
        assert r["pose_dependent"]["minimum_tested_witness_radius_deg"]==magnitude
        assert r["fixed_minus_pose_dependent_witness_deg"]>0


def test_physical_load_replay():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-matched-bias-v1.json"
    j=json.loads(path.read_text())
    access=model.bias.independent.shared.uncertainty.angles.PAIR.envelope.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for r in j["cases"].values():
        for mode,shape in (("fixed",(6,)),("pose_dependent",(3,6))):
            w=r[mode]
            assert w["status"]=="overlap"
            for m in w["models"]:
                arm=access.tare.beam.section_arm(original,(50,70,m["wall_mm"]))
                b=np.array(m["true_minus_reported_rad"])
                assert b.shape==shape
                assert np.max(abs(np.rad2deg(b)))<=w["minimum_tested_witness_radius_deg"]
                assert .2<=m["mass_kg"]<=.3 and np.max(np.abs(m["center_tool_m"]))<=.1
                out=[]
                for q in w["reported_angles_rad"]+b:
                    assert arm.within_limits(q,tol=0)
                    fk=forward_kinematics(arm,q)
                    jac=position_jacobian(arm,q,point_world=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"])
                    out.extend((joint_torques(arm,q,access.loaded.model.source.DENSITY)-jac.T@(m["mass_kg"]*gravity_vector()))[1:3])
                np.testing.assert_allclose(out,m["torque_nm"],atol=1e-12,rtol=0)
                assert max(abs(np.subtract(w["common_corrected_nm"],out)))<=.001


def test_exhausted_search_preserves_unresolved(monkeypatch):
    monkeypatch.setattr(model.bias,"MAX_STEPS",0)
    env=model.bias.independent.shared.uncertainty.angles.PAIR.envelope
    exact=env.fb.dynamics.load(*model.bias.independent.shared.uncertainty.SOURCE)
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    result=model.bias.search(arms,env.access.loaded.model.source.DENSITY,exact["channels"],exact["actual"]["2mm"],.002,pose_dependent=True)
    assert result["status"]=="unresolved" and len(result["iterations"])==1
