import json
from pathlib import Path

from scripts.audit_web_target_raster import compare, controls


def test_target_crop_detects_pin_missed_by_scene_grid():
    result = controls()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-target-raster-controls-v1.json"
    assert result == json.loads(path.read_text())
    for view in ("original", "elevated"):
        a = result["identity"]["views"][view]
        b = result["omitted_pin"]["views"][view]
        assert a["source_target_cells"] > 1000 and a["max_paired_depth_error_mm"] == 0
        assert b["lost_target_cells"] == a["source_target_cells"]
        assert b["max_paired_depth_error_mm"] is None


def test_invalid_candidate_is_unresolved():
    assert compare(b"bad")["status"] == "unresolved"
