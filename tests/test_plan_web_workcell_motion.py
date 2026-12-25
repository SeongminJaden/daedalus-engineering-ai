from scripts.plan_web_workcell_motion import plan


def test_offline_card_preserves_unknown_live_state():
    card = plan()
    assert card["known_completed"][0]["job"] == 400
    assert card["candidate"]["sha256"] != card["source"]["sha256"]
    assert card["candidate"]["sha256"] != card["known_completed"][0]["source_sha256"]
    assert not card["live_verified"] and not card["submission_authorized"]
