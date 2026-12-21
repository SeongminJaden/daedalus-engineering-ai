import json
import numpy as np

from projects.manipulator import embodiment_behavior_clone_entry_load as m


def test_same_pose_payload_torque_difference_matches_independent_moment():
    _,_,pair,_,_,arm,_=m.split.model.source.matched.inputs()
    q=pair["policies"]["learned"]["knots"][0]["q_rad"]
    fk=m.forward_kinematics(arm,q)
    point=fk.tool_position()
    mass=.25
    expected=[-np.dot(fk.joint_axes[j.name],np.cross(point-fk.joint_origins[j.name],mass*m.gravity_vector()))
              for j in arm.actuated_joints()]
    a,b=m.evaluate(arm,q,0.),m.evaluate(arm,q,mass)
    np.testing.assert_allclose(np.subtract(b["signed_holding_nm"],a["signed_holding_nm"]),expected,atol=1e-12)
    assert b["peak_root_normal_stress_pa"]>a["peak_root_normal_stress_pa"]


def test_archive_roster_and_paired_walls():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-entry-load-v1.json").read_text())
    m.fb.bc.verify(d)
    assert m.study()==d and len(d["rows"])==18
    for hz in (192,384):
        for name in ("96+40","116+20","136+0"):
            rows=sorted((r for r in d["rows"] if r["schedule"]==name and r["plant_hz"]==hz),key=lambda r:r["wall_mm"])
            assert len({r["source_pose_sha256"] for r in rows})==1
            for key in ("peak_root_normal_stress_pa","tcp_displacement_norm_m"):
                assert rows[0]["loaded"][key]>rows[1]["loaded"][key]>rows[2]["loaded"][key]
