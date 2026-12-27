import json

import pytest

from scripts import build_label_roll_reference as reference
from scripts.prepare_workcell_label_roll import sha


def test_source_reference_replays_and_retains_camera_blind_spots():
    report = reference.report(reference.build())
    archived = json.loads((reference_path() / "label-roll-source-reference-v1.json").read_bytes())
    assert report == archived
    assert report["source_sha256"] == reference.SOURCE_SHA
    assert not report["service_result"]
    assert all(r["unresolved"] == 0 for rows in report["camera_views"].values() for r in rows)
    assert all(r["source_visible_cues"] == 0 for r in report["camera_views"]["overhead"])
    assert report["named_topology"]["label-roll-spool"]["components"] == 1


def reference_path():
    from pathlib import Path
    return Path(__file__).resolve().parents[1] / "docs" / "physical_ai"


def test_rejects_changed_source_before_review():
    with pytest.raises(ValueError, match="Changed synthetic reference"):
        reference.report(b"changed")
