import hashlib
import json

import scripts.review_app_bound_workcell_pair as study
from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def fixture():
    bundle, first = inputs()
    bundle["schedule"]["sessions"][1]["plan"]["quote_max_usd"] = "8"
    second = json.loads(json.dumps(first))
    second.update(session_id="b", storage_id="disk-b", run_id="second-cloud", started_at="2026-12-25T18:00:00+09:00",
                  shutdown_deadline="2026-12-25T20:00:00+09:00", deallocated_at="2026-12-25T19:59:00+09:00")
    second["residual_resources"][0]["id"] = "disk-b"
    second["charges"][0]["run_id"] = "second-cloud"
    clouds = {r["session_id"]: json.dumps(r).encode() for r in (first, second)}
    settings = b'{"preset":"local-control"}'
    sha = lambda b: hashlib.sha256(b).hexdigest()
    outputs = {name: (ROOT/name).read_bytes() for name in PINS}
    receipts = []
    for i, name in enumerate(PINS):
        sid = ("a", "b")[i]
        receipts.append(dict(file=name, source_sha256=PINS[name], run_id=f"optimizer-{i}",
                             settings_sha256=sha(settings), build="synthetic-build",
                             status="completed", output_sha256=sha(outputs[name]), output_verified=True,
                             measurement_complete=True, cloud_session_id=sid,
                             cloud_receipt_sha256=sha(clouds[sid]),
                             cloud_run_id=json.loads(clouds[sid])["run_id"]))
    return bundle, receipts, clouds, outputs, settings, "synthetic-build", NOW


def test_bound_pair_and_changed_cloud_block(monkeypatch):
    monkeypatch.setattr(study, "pair_review", lambda *a, **kw: dict(local_control=True))
    args = fixture()
    result = study.review(*args)
    assert result["status"] == "declared_bound" and result["comparison"]["local_control"]
    assert not result["spending_authorized"]
    args[2]["b"] += b" "
    result = study.review(*args)
    assert result["comparison"] is None and "cloud_hash_mismatch:b" in result["blockers"]


def test_duplicate_cloud_and_changed_output_never_review(monkeypatch):
    monkeypatch.setattr(study, "pair_review", lambda *a, **kw: (_ for _ in ()).throw(AssertionError()))
    args = fixture()
    args[1][1]["cloud_session_id"] = "a"
    assert study.review(*args)["blockers"] == ["distinct_cloud_sessions_required"]
    args = fixture()
    args[3][list(PINS)[1]] = b"changed"
    assert any(b.startswith("output_hash_mismatch") for b in study.review(*args)["blockers"])


def test_pending_billing_and_settings_block():
    args = fixture()
    args[0]["hosts"][0]["evidence"]["billing"]["verified"] = False
    assert study.review(*args)["status"] == "review_required"
    args = list(fixture())
    args[4] = b'{"preset":"different"}'
    assert study.review(*args)["comparison"] is None


def test_bound_support_review_and_blocked_cloud(monkeypatch):
    monkeypatch.setattr(study, "pair_review", lambda *a, **kw: dict(local_control=True))
    args = fixture()
    result = study.review(*args, support_accel_xz=[4, 0], support_direction_xz=[1, 0])
    support = result["bushing_support"]
    name = "complex-workcell-002.glb"
    assert result["status"] == "declared_bound"
    assert support["candidate_sha256"] == hashlib.sha256(args[3][name]).hexdigest()
    assert support["candidate"]["projected_load_margin_mm"] < support["candidate"]["projected_com_support_margin_mm"]
    assert support["candidate"]["acceleration_interval_m_s2"]["max_m_s2"] > 0
    args[2]["b"] += b" "
    result = study.review(*args, support_accel_xz=[4, 0])
    assert result["status"] == "review_required" and "bushing_support" not in result


def test_app_support_draft_requires_bound_loss(monkeypatch):
    from scripts.screen_workcell_bushing_support import shifted, SOURCE
    import pytest
    monkeypatch.setattr(study, "pair_review", lambda *a, **kw: dict(local_control=True))
    args = fixture()
    args[3][SOURCE] = shifted([-.04, 0, 0])
    row, = (r for r in args[1] if r["file"] == SOURCE)
    row["output_sha256"] = hashlib.sha256(args[3][SOURCE]).hexdigest()
    packet = study.review(*args, support_direction_xz=[1, 0])
    draft = study.draft_support_issue(packet, 8)
    assert draft["candidate_interval"]["max_m_s2"] < 8 < draft["source_interval"]["max_m_s2"]
    assert not draft["submission_authorized"]
    assert study.draft_support_issue(packet, 4) is None
    args[2]["b"] += b" "
    with pytest.raises(ValueError, match="Bound APP review"):
        study.draft_support_issue(study.review(*args, support_direction_xz=[1, 0]), 8)
