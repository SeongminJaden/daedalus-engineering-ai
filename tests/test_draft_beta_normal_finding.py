import copy
import pytest

from scripts.draft_beta_normal_finding import draft
from scripts import review_beta_normal_hierarchy as review


def test_synthetic_bound_deviation_and_identity():
    source, manifest = review.source_fixture("web")
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=review.fixture.sha(source), run_id="synthetic",
                   build="synthetic", preset="synthetic", receipt_reference="control",
                   settings_sha256="0"*64, posted_debit=0, quoted_credits=0, elapsed_seconds=0)
    receipt["output_sha256"] = review.fixture.sha(source)
    same = review.review_web(receipt, source)
    assert draft(same, receipt, 1)["status"] == "below_screening_threshold"
    changed = review.wrong_normals(source, manifest["target"])
    receipt["output_sha256"] = review.fixture.sha(changed)
    result = review.review_web(receipt, changed)
    finding = draft(result, receipt, 1)
    assert finding["status"] == "manual_draft" and finding["submitted"] is False
    assert "Source face" in finding["draft"] and "local screening threshold" in finding["draft"]
    partial = copy.deepcopy(result)
    partial["measurement"]["status"] = "partial"
    assert draft(partial, receipt, 1)["draft"] is None
    with pytest.raises(ValueError):
        draft(result, dict(receipt, output_sha256="1"*64), 1)
    for invalid in (0, 180, float("nan"), True):
        with pytest.raises(ValueError):
            draft(result, receipt, invalid)


def test_unbound_app_is_not_a_finding():
    assert draft(dict(track="app", status="review_required"), {}, 1)["status"] == "review_required"
