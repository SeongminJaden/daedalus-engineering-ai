import json
from pathlib import Path

from scripts.audit_web_fastener_pose import audit


def test_hex_head_pose_ambiguity_and_marker_control():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-fastener-pose-v1.json"
    assert result == json.loads(path.read_text())
    for row in result["rows"]:
        assert row["paired_hits"] > 0
        assert row["changed_hit_mask"] == 0
        assert row["max_paired_depth_difference_m"] < 1e-6
        assert row["hypothetical_marker_shift_px"] > 50
