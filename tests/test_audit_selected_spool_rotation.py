import json
from pathlib import Path

import pytest

from scripts.audit_selected_spool_rotation import compare


def test_hidden_and_duplicate_pairs_do_not_produce_displacement():
    a = dict(time_s=1, anchor="a", rotation=False, status="visible", pixel_xy=[0, 0])
    b = dict(a, rotation=True, status="occluded", pixel_xy=[20, 0])
    assert compare([a, b])[0]["displacement_px"] is None
    assert not compare([a, b])[0]["exceeds_screen"]
    with pytest.raises(ValueError):
        compare([a])
    with pytest.raises(ValueError):
        compare([a, b, b])
    b["status"] = "visible"
    assert compare([a, b])[0]["displacement_px"] == 20


def test_archived_selected_rotation_controls():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/selected-spool-rotation-v1.json"
    report = json.loads(path.read_text())
    assert report["paired_visible"] == 3
    assert report["above_screen"] == 2
    visible = [r for r in report["rows"] if r["displacement_px"] is not None]
    assert [r["time_s"] for r in visible] == [0, 1, 2]
    assert visible[0]["displacement_px"] == 0
    assert all(r["anchor"] == "purple_band" for r in visible)
