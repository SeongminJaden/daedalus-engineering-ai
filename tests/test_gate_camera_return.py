import pytest

from scripts import review_gate_camera_return as review
from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode
from scripts.prepare_workcell_gate_transfer import build


def test_identity_and_delayed_controls():
    c = review.controls()
    a, b = c["identity"], c["delayed"]
    assert a["status"] == b["status"] == "measured"
    assert all(r["newly_occluded"] == r["newly_visible"] == 0 for r in a["rows"])
    raised = next(r for r in b["rows"] if r["view"] == "raised" and r["time_s"] == .53)
    assert raised["source_occluded"] == 0 and raised["newly_occluded"] == 33
    low = next(r for r in b["rows"] if r["view"] == "low" and r["time_s"] == .53)
    assert low["source_occluded"] == 35 and low["newly_occluded"] == 0


def test_bound_receipt_and_unsupported_geometry():
    candidate = build("synchronized")
    receipt = dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                   source_sha256=gate.SOURCE_SHA256, output_sha256=gate.sha(candidate),
                   settings_sha256=gate.sha(b"control"), run_id="control", build="synthetic")
    assert review.review_web(receipt, candidate)["service_provenance_verified"] is False
    with pytest.raises(ValueError, match="receipt"):
        review.review_web(receipt, candidate + b"x")
    doc, binary = parse(candidate)
    node, = [n for n in doc["nodes"] if n.get("name") == "transfer-gate"]
    node["scale"] = [2, 1, 1]
    assert review.measure(encode(doc, binary))["status"] == "unresolved"


def test_app_requires_matching_cloud_before_measurement(monkeypatch):
    monkeypatch.setattr(review, "measure", lambda _: pytest.fail("Unbound measurement"))
    result = review.review_app({}, dict(track="APP", cloud_receipt_sha256="wrong"), b"{}", b"", "unused")
    assert result["measurement"] is None and result["status"] == "review_required"
