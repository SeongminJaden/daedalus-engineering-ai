import pytest

from scripts import draft_label_roll_axial_finding as draft
from scripts import review_workcell_label_roll as review
from tests.test_review_workcell_label_roll import receipt


def test_bound_ridge_draft_and_identity_withheld():
    ridge = review.control("ridge")
    result = draft.web(receipt(ridge, "web"), ridge)
    assert result["status"] == "draft_ready" and not result["submitted"]
    assert result["evidence"]["candidate_midplane_um"] > 1
    assert result["evidence"]["candidate_axial_um"] < -1
    source = review.control("identity")
    assert draft.web(receipt(source, "web"), source)["status"] == "no_qualified_witness"
    with pytest.raises(ValueError, match="receipt"):
        draft.web(receipt(source, "web"), ridge)


def test_unresolved_and_missing_cloud_review_withhold():
    assert draft.finding(dict(review=None))["status"] == "withheld"
    partial = dict(review=dict(axial=dict(source=dict(status="bounded"), candidate=dict(status="unresolved"))))
    assert draft.finding(partial)["reason"] == "axial_bound_unresolved"


def test_app_requires_closed_cloud_evidence_before_drafting():
    import json
    from tests.test_review_app_planned_receipt import inputs
    from tests.test_review_app_cloud_bundle import NOW
    blob = review.control("ridge")
    bundle, cloud = inputs()
    raw = json.dumps(cloud).encode()
    rec = receipt(blob, "app")
    rec.update(cloud_session_id="a", cloud_run_id=cloud["run_id"], cloud_receipt_sha256=review.sha(raw))
    assert draft.app(rec, blob, bundle, raw, NOW)["status"] == "draft_ready"
    bundle["hosts"][0]["evidence"]["host_approval"]["verified"] = False
    assert draft.app(rec, blob, bundle, raw, NOW)["status"] == "withheld"
