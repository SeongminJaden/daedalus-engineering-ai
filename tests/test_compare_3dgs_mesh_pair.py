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
