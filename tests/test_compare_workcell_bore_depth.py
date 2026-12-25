import json
from pathlib import Path

import pytest

from scripts.compare_workcell_bore_depth import control_audit, compare


def test_counter_taper_is_hidden_at_midplane():
    result = control_audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-bore-depth-control-v1.json"
    assert result == json.loads(path.read_text())
    a, middle, b = result["target_sections"]
    assert a["status"] == b["status"] == "outside_screen"
    assert middle["status"] == "within_screen"
    assert a["delta_um"] == pytest.approx(15.76, abs=.02)
    assert b["delta_um"] == pytest.approx(-15.78, abs=.02)
    assert result["other_sections_within_screen"] == 105


def test_invalid_tolerance_rejected_before_loading():
    with pytest.raises(ValueError):
        compare(b"", float("nan"))
