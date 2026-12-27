"""Exercise declared receipt binding and real GLB geometry with local controls."""
import hashlib

from scripts import draft_workcell_pin_tolerance as web_draft
from scripts import review_app_pin_tolerance as app
from scripts import review_web_high_detail_receipt as web
from tests.test_app_bound_workcell_pair import fixture


def receipt(source, candidate):
    return dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                input_sha256=web.sha(source), output_sha256=web.sha(candidate),
                run_id="synthetic-control", build="synthetic", preset="synthetic",
                receipt_reference="local-control", settings_sha256=web.sha(b"synthetic"),
                quoted_credits=0, posted_debit=0, elapsed_seconds=0)


def test_web_bound_geometry_shift_and_identity():
    source, candidate = web.control_candidate(True)
    result = web_draft.draft(receipt(source, candidate), candidate, [.5, .25, .25])
    assert result["status"] == "local_draft" and not result["submission_authorized"]
    w = result["witness"]
    assert w["source_lower_um"] > 0 >= w["candidate_lower_um"]
    assert web_draft.draft(receipt(source, source), source, [.5, .25, .25]) is None


def test_app_bound_geometry_shift_and_cloud_tamper(monkeypatch):
    # Pair-wide review is covered separately. Keep real cloud binding and bore measurement.
    monkeypatch.setattr(app.app, "pair_review", lambda *a, **kw: dict(local_control=True))
    args = fixture()
    _, shifted = web.control_candidate(True)
    name = app.bore.SOURCE
    args[3][name] = shifted
    row, = (r for r in args[1] if r["file"] == name)
    row["output_sha256"] = hashlib.sha256(shifted).hexdigest()
    packet = app.review(*args, [.5, .25, .25])
    assert packet["status"] == "declared_bound"
    result = app.draft(packet)
    assert result["witness"]["source_lower_um"] > 0 >= result["witness"]["candidate_lower_um"]
    assert not result["submission_authorized"]
    args[2][row["cloud_session_id"]] += b" "
    packet = app.review(*args, [.5, .25, .25])
    assert packet["status"] == "review_required" and packet["measurement"] is None
