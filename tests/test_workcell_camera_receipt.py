import json
import os
from pathlib import Path

import pytest

from scripts import review_workcell_camera_receipt as review


def test_synthetic_camera_controls():
    path = os.getenv("WORKCELL_CAMERA_CONTROLS")
    controls = json.loads(Path(path).read_text()) if path else review.controls()
    identity = controls["identity"]["measurement"]
    frozen = controls["frozen"]["measurement"]
    assert controls["synthetic"] and identity["status"] == frozen["status"] == "measured"
    assert len(identity["rows"]) == len(frozen["rows"]) == 4
    assert all(r["source_cells"] > 0 and r["lost_cells"] == 0
               and r["max_paired_depth_error_mm"] == 0 for r in identity["rows"])
    assert any(r["lost_cells"] > 0 for r in frozen["rows"])
    assert not controls["identity"]["service_provenance_verified"]


def test_web_requires_bound_receipt(monkeypatch):
    monkeypatch.setattr(review, "measure", lambda *args: pytest.fail("Unbound measurement"))
    with pytest.raises(ValueError, match="WEB"):
        review.review_web({"track": "APP"}, b"")
    with pytest.raises(ValueError):
        review.review_web({"track": "WEB"}, b"")


def test_app_requires_matching_closed_cloud(monkeypatch):
    monkeypatch.setattr(review, "measure", lambda *args: pytest.fail("Unbound measurement"))
    cloud = b'{"session_id":"s"}'
    receipt = dict(track="APP", cloud_receipt_sha256=review.sha(cloud), cloud_session_id="s")
    monkeypatch.setattr(review, "planned_review", lambda *args: dict(status="review_required", blockers=["not_closed"]))
    result = review.review_app({}, receipt, cloud, b"", "2026-12-26T00:00:00+09:00")
    assert result["measurement"] is None and result["blockers"] == ["not_closed"]
    assert review.review_app({}, receipt, b"changed", b"", "")["blockers"] == ["track_or_cloud_hash_mismatch"]
    receipt["cloud_session_id"] = "other"
    assert review.review_app({}, receipt, cloud, b"", "")["blockers"] == ["cloud_session_mismatch"]


def test_app_measures_only_after_plan_and_output_binding(monkeypatch):
    cloud = b'{"session_id":"s"}'
    receipt = dict(track="APP", cloud_receipt_sha256=review.sha(cloud), cloud_session_id="s", run_id="r")
    monkeypatch.setattr(review, "planned_review", lambda *args: dict(status="declared_closed", blockers=[]))
    calls = []
    def bind(r, candidate):
        calls.append("bind")
        if candidate != b"valid":
            raise ValueError("Output mismatch")
    def measure(candidate, time):
        calls.append("measure")
        assert time == .75
        return dict(output=candidate.decode())
    monkeypatch.setattr(review, "bind", bind)
    monkeypatch.setattr(review, "measure", measure)
    failed = review.review_app({}, receipt, cloud, b"bad", "unused")
    assert failed["measurement"] is None and calls == ["bind"]
    passed = review.review_app({}, receipt, cloud, b"valid", "unused", .75)
    assert passed["status"] == "declared_bound" and calls == ["bind", "bind", "measure"]
    assert passed["spending_authorized"] is False
