import json
from pathlib import Path

from scripts.audit_web_pin_visibility_loss import audit


def test_camera_control_preserves_source_and_rays():
    report = audit()
    assert set(report["controls"]) == {"pin-00-0", "pin-01-0"}
    for control in report["controls"].values():
        assert len(control["rows"]) == 4
        assert all(sum(r["transitions"].values()) == 25 for r in control["rows"])
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-pin-visibility-loss-v1.json"
    assert report == json.loads(path.read_text())
