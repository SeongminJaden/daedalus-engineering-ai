import json
from pathlib import Path

from scripts.audit_web_joint_visibility import audit, controls


def test_joint_visibility_requires_both_targets():
    result = controls()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-joint-visibility-controls-v1.json"
    assert result == json.loads(archive.read_text())
    for view in ("original", "elevated"):
        assert result["identity"]["joint_ready_times_s"][view]["source"] == [.5]
        assert result["identity"]["joint_ready_times_s"][view]["supplied"] == [.5]
        assert result["omitted_second_pin"]["joint_ready_times_s"][view]["supplied"] == []
    missing = [r for r in result["omitted_second_pin"]["rows"] if r["target"] == "pin-01-0"]
    assert all(r["supplied_cells"] == 0 for r in missing)


def test_malformed_candidate_is_unresolved():
    assert audit(b"bad")["status"] == "unresolved"
