import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_release_envelope as model


def test_archive_and_release_lineage():
    result=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-release-envelope-v1.json"
    assert result==json.loads(path.read_text())
    load=model.leg.hold.fb.dynamics.load
    first=load(*model.leg.SOURCE)
    last=load(*model.SOURCE)
    nominal=result["nominal"]["margin_nm"]
    assert abs(nominal-.0004019178254)<1e-10
    for name,expected in (("2mm",.0004614036686),("3mm",.0007188767802)):
        r=result["actual"][name]
        assert r["decision"]=="separated" and abs(r["margin_nm"]-expected)<1e-10
        assert abs(r["margin_nm"]-nominal-r["margin_change_from_nominal_nm"])<1e-12
        assert r["q_rad"][1:]==[src["cases"][name]["release_state"]["q_rad"] for src in (first,last)]
    assert result["actual"]["2mm"]["q_rad"][1:]!=result["actual"]["3mm"]["q_rad"][1:]


def test_physical_witness_independent_jacobian_replay():
    result=model.study()
    access=model.leg.hold.access
    original=access.loaded.model.source.matched.inputs()[-2]
    for r in result["actual"].values():
        predictions=[]
        for w in r["witnesses"]:
            arm=access.tare.beam.section_arm(original,(50,70,w["wall_mm"]))
            m=w["mass_kg"]
            c=np.array(w["center_tool_m"])
            assert .2-1e-12 <= m <= .3+1e-12 and max(abs(c))<=.1+1e-12
            torques=[]
            for q in r["q_rad"]:
                fk=forward_kinematics(arm,q)
                jac=position_jacobian(arm,q,point_world=fk.tool_position()+fk.tool[:3,:3]@c)
                torque=joint_torques(arm,q,access.loaded.model.source.DENSITY)-jac.T@(m*gravity_vector())
                torques.extend(torque[1:3])
            np.testing.assert_allclose(torques,w["torque_nm"],rtol=0,atol=1e-12)
            predictions.append(torques)
        gap=max(abs(np.subtract(*predictions)))
        assert abs(gap-r["certified_gap_lower_nm"])<2e-12 and gap>2*result["per_channel_error_nm"]
