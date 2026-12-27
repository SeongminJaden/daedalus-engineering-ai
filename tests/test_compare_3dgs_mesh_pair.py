import pytest
from scripts import compare_3dgs_mesh_pair as study


def test_missing_guard_is_localized():
    full, missing = study.control_mesh(True), study.control_mesh(False)
    result = study.compare(full, missing)
    assert result["coverage_delta"] == {"guard": 98, "plate": 0, "rail": 0}
    assert not result["service_provenance_verified"] and not result["spending_authorized"]
    assert result["camera_present"]["groups"]["guard"]["max_mm"] < .01


def test_identity_and_invalid_inputs():
    full = study.control_mesh(True)
    assert all(v == 0 for v in study.compare(full, full)["coverage_delta"].values())
    with pytest.raises(ValueError):
        study.mesh(b"")


def test_extra_surface_can_hide_from_center_coverage():
    import numpy as np
    import trimesh

    full = study.control_mesh(True)
    surface = study.mesh(full)
    extra = trimesh.Trimesh(vertices=np.array([[1., 0., 0.], [1., 1., 0.], [1., 0., 1.]]),
                            faces=[[0, 1, 2]], process=False)
    damaged = trimesh.util.concatenate([surface, extra]).export(file_type="glb")
    result = study.compare(full, damaged)
    assert all(v == 0 for v in result["coverage_delta"].values())
    assert result["camera_present"]["centroid_proxy"]["beyond_15mm_area_m2"] == 0
    assert result["camera_absent"]["centroid_proxy"]["beyond_15mm_area_m2"] == pytest.approx(.5)
    assert result["camera_absent"]["centroid_proxy"]["beyond_15mm_area_fraction"] > .99
