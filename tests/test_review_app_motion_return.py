import hashlib
import json

from scripts.prepare_complex_workcell_motion import build
from scripts.review_app_motion_return import review
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def fixture():
    bundle, cloud = inputs()
    source, candidate = build()
    raw = json.dumps(cloud).encode()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    receipt = dict(schema="daedalus.workcell_motion_receipt.v1", track="APP", status="completed",
                   source_sha256=sha(source), output_sha256=sha(candidate), settings_sha256=sha(b"settings"),
                   run_id="synthetic-motion", build="synthetic", cloud_session_id="a",
                   cloud_run_id=cloud["run_id"], cloud_receipt_sha256=sha(raw))
    return bundle, receipt, raw, candidate


def test_declared_closed_motion_binding():
    result = review(*fixture(), NOW)
    assert result["status"] == "declared_bound"
    assert not result["evidence_authenticity_verified"] and not result["spending_authorized"]
    assert result["motion_review"]["track"] == "APP"


def test_changed_receipt_or_session_blocks():
    bundle, receipt, raw, candidate = fixture()
    assert review(bundle, receipt, raw + b" ", candidate, NOW)["blockers"] == ["cloud_receipt_hash_mismatch"]
    receipt["cloud_session_id"] = "other"
    assert review(bundle, receipt, raw, candidate, NOW)["blockers"] == ["cloud_session_mismatch"]


def test_unclosed_or_wrong_candidate_blocks():
    bundle, receipt, raw, candidate = fixture()
    cloud = json.loads(raw)
    cloud["deallocated_at"] = None
    raw = json.dumps(cloud).encode()
    receipt["cloud_receipt_sha256"] = hashlib.sha256(raw).hexdigest()
    assert review(bundle, receipt, raw, candidate, NOW)["status"] == "review_required"
    bundle, receipt, raw, candidate = fixture()
    assert review(bundle, receipt, raw, candidate + b"x", NOW)["status"] == "review_required"


def test_cloud_run_binding_and_optional_pointwise_review():
    bundle, receipt, raw, candidate = fixture()
    receipt["cloud_run_id"] = "another-run"
    assert review(bundle, receipt, raw, candidate, NOW)["blockers"] == ["cloud_run_mismatch"]
    receipt["cloud_run_id"] = json.loads(raw)["run_id"]
    result = review(bundle, receipt, raw, candidate, NOW, pointwise_clearance_mm=.1)
    assert result["motion_review"]["pointwise_clearance"]["status"] == "failed"
