import pytest

from scripts import review_web_workcell_bushing_witness as study
from scripts.review_web_workcell_quality_receipt import synthetic_receipt


def test_synthetic_quantized_witness_is_bound_and_changes_sign():
    r = study.control()
    w = r["review"]
    assert r["synthetic"] and not w["service_provenance_verified"]
    assert w["changed_sign_samples"] > 0 and w["affected_nodes"] == 36
    witness = w["witness"]
    assert (witness["source_metric_um"] > 0) != (witness["candidate_metric_um"] > 0)
    assert w["source_sha256"] != w["static_source_sha256"]


def test_wrong_track_and_output_rejected_before_geometry():
    r = synthetic_receipt(b"source", b"output")
    with pytest.raises(ValueError, match="WEB receipt"):
        study.review(dict(r, track="APP"), b"output")
    with pytest.raises(ValueError, match="mismatched"):
        study.review(r, b"other")
