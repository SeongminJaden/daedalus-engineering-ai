import json
from pathlib import Path

import pytest

from scripts.check_app_return_selection_control import audit as app_audit
from scripts.check_web_target_depth_control import audit as web_audit, shift_target
from scripts.prepare_complex_workcell_motion import build

DOCS = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_web_depth_shift_is_detected_in_both_views():
    result = web_audit()
    assert result == json.loads((DOCS / "web-target-depth-control-v1.json").read_text())
    for view, shifted in result["shifted"]["views"].items():
        assert result["identity"]["views"][view]["max_paired_depth_error_mm"] == 0
        assert shifted["lost_target_cells"] > 0
        assert shifted["max_paired_depth_error_mm"] > 0.1


def test_web_control_rejects_out_of_scope_displacement():
    source, _ = build()
    for delta in ([0, float("nan"), 0], [0, .011, 0], [0, 0]):
        with pytest.raises(ValueError):
            shift_target(source, delta)


def test_app_smaller_defect_does_not_win():
    result = app_audit()
    assert result == json.loads((DOCS / "app-return-selection-control-v1.json").read_text())
    selection = result["selection"]
    rows = selection["rows"]
    selected = rows[selection["selected_sha256"]]
    rejected = next(r for r in rows.values() if r["status"] == "ineligible")
    assert rejected["payload_bytes"] < selected["payload_bytes"]
    assert rejected["failed_screens"] == ["boundary"]
    assert result["tight_cap"]["selected_sha256"] is None
