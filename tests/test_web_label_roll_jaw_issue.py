import pytest

from scripts import draft_web_label_roll_jaw_issue as issue
from scripts.prepare_label_roll_texture_motion import build
from tests.test_label_roll_jaw_clearance import shifted_jaw
from tests.test_label_roll_texture_receipt import bound


def test_separation_draft_is_bound_and_not_submitted():
    source = build()
    assert issue.draft(bound(source, "web"), source) is None
    shifted = shifted_jaw()
    receipt = bound(shifted, "web")
    result = issue.draft(receipt, shifted)
    assert len(result["witnesses"]) == 1
    assert result["witnesses"][0]["candidate"]["min_x_gap_mm"] < 0
    assert "does not prove contact" in result["markdown"]
    assert not result["submission_authorized"]
    receipt["output_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="mismatched"):
        issue.draft(receipt, shifted)
