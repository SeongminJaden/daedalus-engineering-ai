import pytest

from scripts import screen_beta_bushing_axis_tilt as study


def test_axis_tilt_controls_and_registration():
    result = study.controls()
    identity, shifted, app = (result[k] for k in ("web_identity", "web_shifted", "app_rounded"))
    assert not result["service_result"]
    assert identity["sign_changes"] == 0
    assert identity["rows"][0]["source"]["clearance_um"] > 0
    assert identity["rows"][1]["source"]["clearance_um"] < 0
    assert shifted["rows"][0]["returned"]["clearance_um"] < 0
    assert shifted["sign_changes"] == 1
    assert app["rows"][0]["source"]["clearance_um"] > 0
    assert app["sign_changes"] == 0


def test_bound_guards_reject_unmatched_web_and_unapproved_app():
    source = study.seat.case.build()
    with pytest.raises(ValueError, match="WEB receipt"):
        study.web_review({}, source)
    result = study.app_review({}, {}, b"{}", source, "2026-12-27T18:00:00+09:00")
    assert result["status"] == "review_required" and result["measurement"] is None
