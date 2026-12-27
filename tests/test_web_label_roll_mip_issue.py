import pytest

from scripts import draft_web_label_roll_mip_issue as issue
from scripts.review_label_roll_texture_mips import reduced_control
from scripts.prepare_label_roll_texture_motion import build
from tests.test_label_roll_texture_receipt import bound


def test_only_bound_contrast_loss_creates_local_draft():
    source = build()
    assert issue.draft(bound(source, "web"), source) is None
    reduced = reduced_control(5)
    receipt = bound(reduced, "web")
    result = issue.draft(receipt, reduced)
    assert result["status"] == "local_draft" and result["witnesses"]
    assert all(w["candidate_contrast"] < .5 * w["source_contrast"] for w in result["witnesses"])
    assert not result["submission_authorized"]
    receipt["input_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        issue.draft(receipt, reduced)
