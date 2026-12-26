import pytest

from scripts import review_gate_scene_return as review
from scripts import review_workcell_gate_return as gate


def receipt(candidate):
    return dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                source_sha256=gate.SOURCE_SHA256, output_sha256=gate.sha(candidate),
                settings_sha256=gate.sha(b"control"), run_id="synthetic", build="synthetic")


def test_bound_controls_and_texture_failure():
    results = review.controls()["controls"]
    identity = results["identity"]
    assert identity["service_provenance_verified"] is False
    assert identity["measurement"]["screen"]["local_preflight_passed"]
    for key in ("blank_texture", "shifted_uv"):
        screen = results[key]["measurement"]["screen"]
        assert screen["static_scene_unchanged"] and screen["task_status"] == "screen_passed"
        assert not screen["texture"]["passes"] and not screen["local_preflight_passed"]


def test_mismatched_receipts_do_not_measure(monkeypatch):
    source = gate.source_blob()
    monkeypatch.setattr(review, "measure", lambda _: pytest.fail("Unbound measurement"))
    with pytest.raises(ValueError, match="receipt"):
        review.review_web(receipt(source), source + b"x")
    result = review.review_app({}, dict(track="APP", cloud_receipt_sha256="wrong"), b"{}", source, "unused")
    assert result["status"] == "review_required" and result["measurement"] is None


def test_declared_closed_app_receipt_routes_to_scene_review():
    import json
    from tests.test_review_app_planned_receipt import inputs
    from tests.test_review_app_cloud_bundle import NOW

    bundle, cloud = inputs()
    cloud_bytes = json.dumps(cloud, sort_keys=True).encode()
    candidate = gate.source_blob()
    app_receipt = dict(receipt(candidate), track="APP", cloud_session_id="a",
                       cloud_receipt_sha256=gate.sha(cloud_bytes))
    result = review.review_app(bundle, app_receipt, cloud_bytes, candidate, NOW)
    assert result["status"] == "declared_bound"
    assert result["measurement"]["screen"]["local_preflight_passed"]
    assert not result["spending_authorized"] and not result["evidence_authenticity_verified"]
