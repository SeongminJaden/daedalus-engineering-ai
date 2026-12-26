import json
from pathlib import Path

from scripts import audit_web_channel_candidate as audit


def test_candidate_controls_reproduce():
    data = audit.controls()
    assert data == json.loads(Path("docs/physical_ai/web-channel-candidate-controls-v1.json").read_text())
    identity = data["identity"]
    assert identity["local_resources"]["byte_ratio"] == 1
    assert identity["local_resources"]["supplied"]["declared_node_triangles"] == 499146
    assert identity["local_resources"]["service_gpu_seconds"] is None
    assert identity["status"] == "measured"
    assert all(r["max_error_mm"] == 0 for r in identity["motion"].values())
    assert identity["topology"]["changed_nodes"] == []
    assert all(r["reference_mm"] == r["supplied_mm"] for r in identity["clearance"])
    assert identity["camera"]["lost_ready_times_s"] == []
    assert identity["clearance_screen"]["status"] == "within_screen"
    assert data["displaced_rail_contract"]["status"] == "within_contract"
    assert all(r["max_error_mm"] == 0 for r in data["displaced_rail_motion"].values())
    assert data["displaced_rail_clearance"]["status"] == "outside_screen"
    assert data["displaced_rail_clearance"]["minimum_mm"] == 0
    assert data["dropped_contract"]["status"] == "review_contract"
    assert data["dropped_motion"]["pin-01-0"]["max_error_mm"] > 30
    assert all(r["status"] == "outside_screen" for r in data["original_motion"].values())


def test_missing_channel_cannot_be_measured_as_valid():
    reference, _ = audit.export.candidate()
    dropped = audit.drop_channel(reference, "pin-01-0")
    assert audit.audit(dropped)["status"] == "unresolved_contract"
