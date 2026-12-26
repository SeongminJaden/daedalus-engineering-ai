import json
from pathlib import Path

from scripts import audit_web_channel_candidate as audit


def test_candidate_controls_reproduce():
    data = audit.controls()
    assert data == json.loads(Path("docs/physical_ai/web-channel-candidate-controls-v1.json").read_text())
    identity = data["identity"]
    assert identity["status"] == "measured"
    assert all(r["max_error_mm"] == 0 for r in identity["motion"].values())
    assert identity["topology"]["changed_nodes"] == []
    assert all(r["reference_mm"] == r["supplied_mm"] for r in identity["clearance"])
    assert identity["camera"]["lost_ready_times_s"] == []
    assert data["dropped_contract"]["status"] == "review_contract"
    assert data["dropped_motion"]["pin-01-0"]["max_error_mm"] > 30
    assert all(r["status"] == "outside_screen" for r in data["original_motion"].values())


def test_missing_channel_cannot_be_measured_as_valid():
    reference, _ = audit.export.candidate()
    dropped = audit.drop_channel(reference, "pin-01-0")
    assert audit.audit(dropped)["status"] == "unresolved_contract"
