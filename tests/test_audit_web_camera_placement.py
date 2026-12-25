import json
from pathlib import Path

from scripts.audit_web_camera_placement import audit


def test_pinned_camera_placement_sensitivity():
    report = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-camera-placement-v1.json"
    assert report == json.loads(path.read_text())
    assert all(sum(row["transitions"].values()) == 25 for row in report["rows"])
    center = report["rows"][2]["transitions"]
    assert center == {"occluded_to_visible":25}
    assert report["rows"][0]["transitions"]["visible_to_visible"] == 8
    assert report["rows"][-1]["transitions"]["visible_to_visible"] == 8
