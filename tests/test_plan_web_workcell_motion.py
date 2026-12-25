import json
from pathlib import Path

import pytest

from scripts.plan_web_workcell_motion import plan, reject_completed


def test_offline_card_preserves_unknown_live_state():
    card = plan()
    assert {400, 402, 405} <= {r["job"] for r in card["known_completed"]}
    assert card["candidate"]["sha256"] != card["source"]["sha256"]
    assert card["candidate"]["sha256"] != card["known_completed"][0]["source_sha256"]
    assert not card["live_verified"] and not card["submission_authorized"]


def test_historical_inputs_cannot_be_resubmitted():
    card = plan()
    assert {346, 350, 356, 386, 388, 390, 392, 398, 400, 402, 405} == {r["job"] for r in card["known_completed"]}
    for row in card["known_completed"]:
        with pytest.raises(ValueError, match="Already completed"):
            reject_completed(row["source_sha256"], card["known_completed"])


def test_saved_card_matches_current_historical_checks():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-workcell-motion-followup-v1.json"
    assert json.loads(path.read_text()) == plan()
