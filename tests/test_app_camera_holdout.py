from scripts.audit_app_camera_holdout import audit


def test_heldout_view_detects_independent_but_not_shared_frame_shift():
    results = audit()["results"]
    assert results["identity"]["max_position_error_mm"] < 1e-8
    assert results["one_view_shift"]["max_heldout_error_px"] > .1
    assert abs(results["shared_shift"]["max_position_error_mm"] - 10) < 1e-8
    assert results["shared_shift"]["max_heldout_error_px"] < 1e-8
