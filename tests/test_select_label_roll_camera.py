import json
from pathlib import Path

from scripts.select_label_roll_camera import select


def test_selection_requires_resolved_visible_frames():
    row = dict(name="a", min_visible=1, total_visible=4, min_spacing_px=0, order=0, unresolved=0)
    assert select([dict(row, unresolved=1), dict(row, min_visible=0)]) is None
    assert select([row, dict(row, name="b", min_visible=2, order=1)]) == "b"
    assert select([row, dict(row, name="b", order=1)]) == "a"


def test_archived_camera_selection_matches_rows():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/label-roll-camera-selection-v1.json"
    report = json.loads(path.read_text())
    for candidate in report["candidates"]:
        counts = [sum(r["status"] == "visible" and r["time_s"] == t for r in candidate["rows"])
                  for t in (0, 1, 2)]
        assert candidate["min_visible"] == min(counts)
        assert candidate["total_visible"] == sum(counts)
        assert candidate["unresolved"] == sum(r["status"] == "unresolved" for r in candidate["rows"])
    assert select(report["candidates"]) == report["selected"] == "right"
