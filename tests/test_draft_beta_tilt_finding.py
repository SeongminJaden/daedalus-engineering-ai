import pytest

from scripts import screen_beta_bushing_axis_tilt as study
from scripts.draft_beta_tilt_finding import finding


def test_synthetic_tilt_loss_and_margin():
    source = study.seat.case.build()
    shifted = study.seat.shifted_control(source)
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=study.sha(source), output_sha256=study.sha(shifted),
                   run_id="synthetic", build="synthetic", preset="synthetic",
                   receipt_reference="control", settings_sha256="0"*64,
                   posted_debit=0, quoted_credits=0, elapsed_seconds=0)
    result = study.web_review(receipt, shifted)
    draft = finding(result, receipt, 1)
    assert draft["status"] == "manual_draft" and not draft["submitted"]
    assert draft["witness"]["source"]["clearance_um"] >= 1
    assert draft["witness"]["returned"]["clearance_um"] <= -1
    assert finding(result, receipt, 1e6)["status"] == "no_supported_loss"
    with pytest.raises(ValueError):
        finding(result, receipt, float("nan"))
    with pytest.raises(ValueError):
        finding(result, dict(receipt, run_id="other"), 1)


def test_unbound_app_and_no_loss():
    assert finding(dict(track="app", status="review_required"), {}, 1)["draft"] is None
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   run_id="control", input_sha256="a", output_sha256="b")
    review = dict(track="web", run_id="control", measurement=dict(source_sha256="a", output_sha256="b",
                  rows=[dict(source=dict(clearance_um=1), returned=dict(clearance_um=2))]))
    assert finding(review, receipt, 1)["status"] == "no_supported_loss"
