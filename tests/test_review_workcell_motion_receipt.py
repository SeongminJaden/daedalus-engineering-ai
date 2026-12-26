import pytest

from scripts.prepare_complex_workcell_motion import build
from scripts.review_workcell_motion_receipt import bind, control, sha


def test_manual_binding_rejects_wrong_track_and_output():
    animated, frozen = build()
    receipt = dict(schema="daedalus.workcell_motion_receipt.v1", track="WEB", status="completed",
                   source_sha256=sha(animated), output_sha256=sha(frozen),
                   settings_sha256=sha(b"settings"), run_id="synthetic", build="fixture")
    bind(receipt, frozen)
    with pytest.raises(ValueError):
        bind(receipt, animated)
    receipt["track"] = "APP"
    with pytest.raises(ValueError, match="cloud"):
        bind(receipt, frozen)
    receipt.update(cloud_session_id="fixture-session", cloud_receipt_sha256=sha(b"receipt"))
    bind(receipt, frozen)


def test_frozen_control_is_not_service_evidence():
    result = control()
    assert result["synthetic"] and not result["service_provenance_verified"]
    assert result["sampled_exposures"] == 24
    assert result["relative_translation_error_mm"] == pytest.approx(30)
    assert result["max_centroid_error_px"] > 10
