from scripts import draft_web_label_roll_texture_issue as issue
from scripts.prepare_label_roll_texture_motion import build, shifted_control
from tests.test_label_roll_texture_receipt import bound


def test_identity_does_not_create_issue_and_shift_has_witnesses():
    source = build()
    assert issue.draft(bound(source, "web"), source) is None
    shifted = shifted_control(source)
    result = issue.draft(bound(shifted, "web"), shifted)
    assert result["reason"] == "appearance"
    assert result["witnesses"]
    assert all(w["reason"] == "appearance" for w in result["witnesses"])
    assert not result["submission_authorized"] and not result["evidence_authenticity_verified"]
