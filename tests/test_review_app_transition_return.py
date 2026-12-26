import hashlib
import json

from scripts.review_app_transition_return import review
from tests.test_review_app_motion_return import fixture
from tests.test_review_app_cloud_bundle import NOW


def test_closed_declared_session_and_transition_control():
    bundle,receipt,cloud,candidate=fixture()
    r=review(bundle,receipt,cloud,candidate,NOW)
    assert r["status"]=="declared_bound" and not r["spending_authorized"]
    assert not r["evidence_authenticity_verified"]
    assert all(x["status"]=="event_outside_window_or_missing" for x in r["transition_review"]["rows"])


def test_unclosed_or_changed_evidence_never_runs_transition(monkeypatch):
    import scripts.review_app_transition_return as mod
    def forbidden(*args):
        raise AssertionError("Transition review must not run")
    monkeypatch.setattr(mod,"compare",forbidden)
    bundle,receipt,cloud,candidate=fixture()
    assert review(bundle,receipt,cloud+b" ",candidate,NOW)["blockers"]==["cloud_receipt_hash_mismatch"]
    data=json.loads(cloud)
    data["deallocated_at"]=None
    cloud=json.dumps(data).encode()
    receipt["cloud_receipt_sha256"]=hashlib.sha256(cloud).hexdigest()
    assert review(bundle,receipt,cloud,candidate,NOW)["status"]=="review_required"
