import json
from pathlib import Path

from scripts import app_gripper_engagement as engagement
from scripts import build_web_indexer_evidence as web


def test_engagement_detects_lift_with_unchanged_aperture():
    result = engagement.controls()
    assert all(r["status"] == "within_screen" for r in result["aperture_only"]["sections"])
    assert all(r["status"] == "outside_screen" for r in result["lifted"]["sections"])
    assert all(r["supplied_overlap_mm"] == 0 for r in result["lifted"]["sections"])
    assert result == json.loads(Path("docs/physical_ai/app-gripper-engagement-v1.json").read_bytes())


def test_indexer_packet_separates_failure_mechanisms():
    result = web.controls()
    assert result["identity"]["screens"]["topology"]["status"] == "within_screen"
    assert result["shifted_guard"]["screens"]["clearance"]["status"] == "outside_screen"
    assert result["shifted_guard"]["screens"]["topology"]["status"] == "within_screen"
    assert result["open_guard"]["screens"]["topology"]["changed_parts"] == ["indexer-guard"]
    for packet in (result["identity"], result["shifted_guard"], result["open_guard"]):
        for screen in packet["screens"].values():
            assert (screen["source_sha256"], screen["supplied_sha256"]) == (
                packet["source_sha256"], packet["supplied_sha256"])
    assert result == json.loads(Path("docs/physical_ai/web-indexer-evidence-v1.json").read_bytes())
