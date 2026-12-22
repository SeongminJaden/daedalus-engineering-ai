import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_rib_load as model


def test_force_moment_transport_and_ligament_components():
    r = model.section([2.,0.,0.],[0.,0.,0.],[0.,-10.,0.],1,3.,12.)
    assert r["section_moment_nm"] == pytest.approx([0.,0.,-.02])
    assert r["normal_pa"] == pytest.approx(.02 / (18e-9))
    assert r["transverse_shear_pa"] == pytest.approx(3 / 36e-6)
    a = model.section([2.,0.,0.],[.01,0.,0.],[0.,0.,0.],0,3.,12.)
    assert a["normal_pa"] == pytest.approx(2/36e-6)
    assert a["torsion_nm"] == .01 and a["transverse_shear_pa"] == 0


def test_archive_and_failure_retention():
    doc = model.study()
    p = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-rib-load-v1.json"
    assert doc == json.loads(p.read_text())
    assert len(doc["sites"]) == 8
    assessed = [r for r in doc["rows"] if r["cases"]]
    assert len(assessed) == 3 and len(doc["rows"]) == 9
    for row in assessed:
        for case in row["cases"].values():
            assert len(case["trials"]) == 8
            assert case["peaks"]["normal_pa"]["value"] > 50e6
            assert case["peaks"]["transverse_shear_pa"]["value"] < .25e6
            assert not case["passes_all_cases"]
