import json

import pytest

from scripts import review_workcell_gate_return as review
from scripts.prepare_animated_slide import parse, encode
from scripts.prepare_workcell_gate_transfer import build, separation


@pytest.fixture(scope="module")
def controls():
    return review.controls()


def test_decoded_gate_tracks_match_independent_schedule(controls):
    identity, delayed = controls["identity"], controls["delayed"]
    assert identity["status"] == delayed["status"] == "measured"
    assert identity["overlapping_samples"] == identity["changed_overlap_samples"] == 0
    assert delayed["overlapping_samples"] == delayed["changed_overlap_samples"] == 13
    assert all(r["gate_angle_error_deg"] < 1e-8 and r["pallet_translation_error_mm"] < 1e-8
               for r in identity["rows"])
    assert max(abs(r["source_axis_gap_mm"] - separation(r["time_s"], "synchronized")*1000)
               for r in identity["rows"]) < .0001
    assert min(r["output_axis_gap_mm"] for r in delayed["rows"]) < -9.89


def test_unsupported_transform_is_unresolved():
    doc, binary = parse(build("synchronized"))
    node, = [n for n in doc["nodes"] if n.get("name") == "transfer-gate"]
    node["scale"] = [2, 1, 1]
    result = review.measure(encode(doc, binary))
    assert result["status"] == "unresolved" and "rigid root" in result["reason"]


def test_receipt_and_cloud_binding_fail_closed(monkeypatch):
    candidate = build("synchronized")
    receipt = dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                   source_sha256=review.SOURCE_SHA256, output_sha256=review.sha(candidate),
                   settings_sha256=review.sha(b"synthetic"), run_id="control", build="synthetic")
    review.bind(receipt, candidate, "WEB")
    with pytest.raises(ValueError):
        review.bind(receipt, candidate + b"x", "WEB")
    monkeypatch.setattr(review, "measure", lambda _: pytest.fail("Unbound measurement"))
    cloud = b'{"session_id":"s"}'
    app = dict(receipt, track="APP", cloud_session_id="s", cloud_receipt_sha256=review.sha(cloud))
    monkeypatch.setattr(review, "planned_review", lambda *args: dict(status="review_required", blockers=["open"]))
    result = review.review_app({}, app, cloud, candidate, "unused")
    assert result["measurement"] is None and result["blockers"] == ["open"]
    assert review.review_app({}, app, b"changed", candidate, "unused")["measurement"] is None
