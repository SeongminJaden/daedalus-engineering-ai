import pytest

import scripts.review_workcell_delay_receipt as module


def comparison():
    return dict(schema="daedalus.workcell_transition_return.v1", rows=[
        dict(node="pin", obstacle="rail", directed_window_s=[0., 1.],
             source_status="bracketed_first_below", candidate_status="bracketed_first_below",
             source_interval_s=[.2, .201], candidate_interval_s=[.22, .221])])


def test_web_requires_web_receipt_and_binds_before_screen(monkeypatch):
    def bound(candidate, receipt):
        assert candidate == b"candidate" and receipt["run_id"] == "run"
        return comparison()
    monkeypatch.setattr(module, "compare", bound)
    with pytest.raises(ValueError, match="WEB"):
        module.review_web(dict(track="APP"), b"candidate", .005)
    result = module.review_web(dict(track="WEB", run_id="run"), b"candidate", .005)
    assert result["delay_screen"]["rows"][0]["status"] == "exceeds_delay_cap"
    assert not result["service_provenance_verified"]


def test_app_never_screens_unclosed_evidence(monkeypatch):
    monkeypatch.setattr(module, "review_app", lambda *a: dict(status="review_required", blockers=["unclosed"]))
    monkeypatch.setattr(module, "screen", lambda *a: pytest.fail("Unclosed APP evidence screened"))
    result = module.review_desktop({}, {}, b"", b"", "time", .005)
    assert result["delay_screen"] is None and result["blockers"] == ["unclosed"]


def test_app_screens_only_bound_transition(monkeypatch):
    monkeypatch.setattr(module, "review_app", lambda *a: dict(
        status="declared_bound", blockers=[], transition_review=comparison()))
    result = module.review_desktop({}, {}, b"", b"", "time", .025)
    assert result["delay_screen"]["rows"][0]["status"] == "within_delay_cap"
    assert not result["spending_authorized"]


def test_local_identity_receipt_round_trip():
    from hashlib import sha256
    from scripts.prepare_complex_workcell_motion import build

    source, _ = build()
    digest = lambda b: sha256(b).hexdigest()
    receipt = dict(schema="daedalus.workcell_motion_receipt.v1", track="WEB", status="completed",
                   source_sha256=digest(source), output_sha256=digest(source),
                   settings_sha256=digest(b"local-control"), run_id="identity-control",
                   build="local-control")
    result = module.review_web(receipt, source, .005)
    assert all(row["status"] == "within_delay_cap" for row in result["delay_screen"]["rows"])
    with pytest.raises(ValueError, match="receipt"):
        module.review_web(receipt, source + b"x", .005)
