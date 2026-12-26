import json
from pathlib import Path

import pytest

from scripts import screen_app_gripper_workpiece as app
from scripts import screen_web_workcell_rail_offset as web


def test_rail_offset_is_not_a_clearance_fix():
    report = web.audit()
    assert report == json.loads(Path("docs/physical_ai/web-rail-offset-control-v1.json").read_bytes())
    assert all(r["shifted_gap_mm"] == 0 for r in report["clearance"] if r["source_gap_mm"] == 0)
    assert all(r["shifted_fixed_node"].startswith("roller-") for r in report["clearance"])
    assert any(r["source_visible"] != r["supplied_visible"] for r in report["camera_rows"])
    source, _ = web.build()
    with pytest.raises(ValueError, match="registered"):
        web.offset_rail(source, .003)


def test_workpiece_width_and_height_are_separate():
    result = app.controls()
    assert result == json.loads(Path("docs/physical_ai/app-gripper-workpiece-control-v1.json").read_bytes())
    identity, closed, lifted = (result["cases"][k] for k in ("identity", "closed", "lifted"))
    assert identity["all_sampled_engagement_pass"] and not identity["all_sampled_clearance_pass"]
    assert min(r["worst_width_clearance_mm"] for r in identity["sections"]) == pytest.approx(-.5, abs=1e-4)
    assert min(r["worst_width_clearance_mm"] for r in closed["sections"]) == pytest.approx(-1.5, abs=1e-4)
    assert not lifted["all_sampled_engagement_pass"]
