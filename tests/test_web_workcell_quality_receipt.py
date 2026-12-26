import pytest

from scripts import review_web_workcell_quality_receipt as study


def test_declared_receipt_rejects_wrong_track_and_output():
    receipt = study.synthetic_receipt(b"source", b"candidate")
    with pytest.raises(ValueError, match="WEB receipt"):
        study.review(dict(receipt, track="APP"), b"candidate")
    with pytest.raises(ValueError, match="mismatched"):
        study.review(receipt, b"changed")


def test_frozen_control_keeps_bound_identity_and_failure():
    result = study.control()
    review = result["review"]
    assert result["synthetic"] and not review["service_provenance_verified"]
    assert review["source_sha256"] == review["quality"]["source_sha256"]
    assert review["output_sha256"] == review["quality"]["candidate_sha256"]
    assert review["quality"]["gates"]["camera"] == "fail"
    assert review["quality"]["decision"] == "fail"
