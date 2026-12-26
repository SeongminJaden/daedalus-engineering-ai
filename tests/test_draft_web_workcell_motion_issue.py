import copy
import json
from pathlib import Path

import pytest

from scripts.draft_web_workcell_motion_issue import draft

CONTROL = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-workcell-quality-receipt-control-v1.json"


def test_control_drafts_one_motion_mechanism():
    packet = json.loads(CONTROL.read_text())["review"]
    report = draft(packet)
    assert report["observed_status"] == "static_without_channel"
    assert len(report["affected_tracks"]) == 2
    assert "30.000 mm" in report["markdown"]
    assert not report["submission_authorized"] and not report["service_provenance_verified"]
    good = copy.deepcopy(packet)
    good["quality"]["motion_geometry"]["motion_pass"] = True
    assert draft(good) is None


def test_rejects_mismatched_evidence():
    packet = json.loads(CONTROL.read_text())["review"]
    packet["quality"]["candidate_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="identity"):
        draft(packet)
