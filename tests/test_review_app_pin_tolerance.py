import pytest
from scripts import review_app_pin_tolerance as study


def test_unbound_pair_withholds_measurement(monkeypatch):
    monkeypatch.setattr(study.app, "review", lambda *args: dict(status="review_required", blockers=["cloud"]))
    monkeypatch.setattr(study.bore, "compare", lambda *args: pytest.fail("Unbound measurement"))
    result = study.review({}, [], {}, {}, b"", "test", "2026-12-27T00:00:00Z", [1, 1, 1])
    assert result["status"] == "review_required" and result["measurement"] is None


def test_bound_hash_mismatch_rejected(monkeypatch):
    monkeypatch.setattr(study.app, "review", lambda *args: dict(status="declared_bound", blockers=[]))
    monkeypatch.setattr(study.bore, "compare", lambda *args: dict(source_sha256="a", candidate_sha256="b"))
    with pytest.raises(ValueError, match="Changed"):
        study.review({}, [dict(file=study.bore.SOURCE, source_sha256="a", output_sha256="c")],
                     {}, {study.bore.SOURCE: b""}, b"", "test", "2026-12-27T00:00:00Z", [1, 1, 1])
