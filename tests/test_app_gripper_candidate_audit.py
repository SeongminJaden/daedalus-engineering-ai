import json
from pathlib import Path

from scripts import audit_app_gripper_candidate as audit


def test_refined_and_coarse_controls():
    data = audit.controls()
    assert data == json.loads(Path("docs/physical_ai/app-gripper-candidate-controls-v1.json").read_text())
    identity, coarse = data["identity"], data["coarse_control"]
    assert identity["reference_sha256"] == identity["supplied_sha256"]
    assert set(identity["functional"].values()) == {"within_screen"}
    assert set(coarse["functional"].values()) == {"within_screen"}
    assert coarse["local_resources"]["node_triangle_ratio"] == 1 / 64
    assert coarse["local_resources"]["byte_ratio"] < .04
    assert coarse["local_resources"]["service_credits"] is None
    assert coarse["supplied_faces"] * 64 == coarse["reference_faces"]
    assert coarse["changed_invariants"] == {}
    assert identity["insertion_margin_pass"]
    shifted = data["inward_jaw_control"]
    assert not shifted["insertion_margin_pass"]
    assert shifted["minimum_sampled_clearance_mm"] < 0
    assert shifted["changed_invariants"] == {}
    assert data["missing_tooth_function"]["aperture"] == "outside_screen"
