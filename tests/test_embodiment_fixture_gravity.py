import json

import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_gravity as study


def test_horizontal_forearm_own_weight_and_eccentric_payload_with_hand_levers():
    _,_,arm=next(study.frozen_arms())
    row=study.knot(arm,np.zeros(6),.55,[.04,.02,.03])
    link=arm.link("forearm")
    g=-study.gravity_vector()[1]
    np.testing.assert_allclose(row["forearm_self_moment_nm"],[0.,0.,-g*link.mass_kg(2700.)*link.length_m/2])
    distal=sum(arm.link(name).length_m for name in ("forearm","wrist_roll_body","wrist_pitch_body","tool_flange"))
    np.testing.assert_allclose(row["payload_moment_nm"],[.03*.55*g,0.,-(distal+.04)*.55*g])
    assert row["extreme_root_normal_stress_pa"]==pytest.approx(abs(row["root_moment_local_nm"][2])/link.genome.section_properties().s_x_m3)


def test_all_development_sites_and_components():
    archive=json.loads((study.ROOT/"embodiment-fixture-gravity-v1.json").read_text())
    assert {r["task_id"] for r in archive["cases"]}==set(study.DEVELOPMENT_IDS)
    rows=[s for c in archive["cases"] for s in c["knots"]]
    assert len(rows)==104 and all(s["solved"] for s in rows)
    for s in rows:
        np.testing.assert_allclose(np.sum([s[k] for k in ("forearm_self_moment_nm","downstream_link_moment_nm","payload_moment_nm")],axis=0),
                                   s["virtual_work_moment_nm"],atol=1e-12)
        assert abs(s["jacobian_elbow_holding_nm"]-s["projected_elbow_holding_nm"])<1e-12
        assert s["tip_transverse_deflection_m"]==pytest.approx(np.linalg.norm(s["tip_transverse_deflection_local_m"]))


def test_disagreeing_independent_moment_prevents_beam_interpretation(monkeypatch):
    _,_,arm=next(study.frozen_arms())
    monkeypatch.setattr(study,"virtual_moment",lambda *args:np.array([1.,2.,3.]))
    with pytest.raises(ValueError,match="moments disagree"):
        study.knot(arm,np.zeros(6),.55,[.04,.02,0.])
