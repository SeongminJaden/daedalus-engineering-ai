import numpy as np
import pytest

from projects.manipulator import embodiment_frame_support_diagnosis as study


def test_directional_boundary_and_reason():
    normals = np.vstack([np.eye(3), -np.eye(3)])
    planes = np.column_stack([normals, -np.ones(6)])
    inside = study.diagnose([1,0,0], planes, 1.5)
    outside = study.diagnose([1.1,0,0], planes, 1.5)
    assert inside["hull_supported"] and outside["reason"] == "direction_outside_hull"
    assert outside["hull_ray_margin_m"] == pytest.approx(-.1)
    assert study.diagnose([0,0,0], planes, 1.5)["hull_ray_limit_m"] is None
    with pytest.raises(ValueError):
        study.diagnose([np.nan,0,0], planes, 1.5)


def test_registered_controls_and_unobserved_cases():
    doc = study.audit()
    assert len(doc["rows"]) == 6 and doc["busbar"]["policy_support"] is None
    assert doc["eligible_on_all_admitted_marks"] == dict(hull=[],radial=[])
    for row in doc["rows"]:
        d = row["diagnosis"]
        if row["fixture"] == "carton":
            assert d["reason"] == "outside_training_radius"
            assert d["hull_ray_margin_m"] < d["radial_margin_m"] < 0
            assert all(v is None for v in row["archived_static_pass"].values())
        else:
            assert d["reason"] == "inside_both"
            assert all(v == (row["arm"]=="short") for v in row["archived_static_pass"].values())
