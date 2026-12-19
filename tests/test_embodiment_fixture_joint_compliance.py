import json
import pytest

from projects.manipulator import embodiment_fixture_joint_compliance as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_increment_equals_tip_moment_rotation_times_length():
    d=study.study()
    archive=json.loads((ROOT/"embodiment-fixture-joint-compliance-v1.json").read_bytes())
    for plane in ("deflection_y","deflection_z"):
        rigid=d["cases"][-1]["planes"][plane]
        assert rigid["root_rotation_m_per_n"] == 0
        for case, stored in zip(d["cases"][:-1],archive["cases"][:-1],strict=True):
            r=case["planes"][plane]
            rotation_at_3n = 3*d["length_m"]/case["stiffness_nm_rad"]
            assert 3*(r["total_m_per_n"]-rigid["total_m_per_n"]) == pytest.approx(rotation_at_3n*d["length_m"])
            assert r["first_frequency_hz"] == pytest.approx(stored["planes"][plane]["first_frequency_hz"],rel=2e-7)
            assert r["first_frequency_hz"] < rigid["first_frequency_hz"]


def test_common_stiffness_preserves_plane_order():
    d=study.study()
    for case in d["cases"]:
        y,z=(case["planes"][k] for k in ("deflection_y","deflection_z"))
        assert y["root_rotation_m_per_n"] == z["root_rotation_m_per_n"]
        assert y["total_m_per_n"] < z["total_m_per_n"]
        assert y["first_frequency_hz"] > z["first_frequency_hz"]
