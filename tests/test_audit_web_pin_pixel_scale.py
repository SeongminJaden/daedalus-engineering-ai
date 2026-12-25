import json
from pathlib import Path

import pytest

from scripts.audit_web_pin_pixel_scale import audit


def test_registered_pixel_scale_and_resolution_scaling():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-pin-pixel-scale-v1.json"
    assert result == json.loads(path.read_text())
    groups = {}
    for row in result["rows"]:
        groups.setdefault((row["time_s"], row["node"], row["view"]), []).append(row)
    for rows in groups.values():
        rows.sort(key=lambda row: row["height"])
        base = rows[0]["one_mm_y_shift_px"]
        assert rows[1]["one_mm_y_shift_px"] == pytest.approx(2 * base)
        assert rows[2]["one_mm_y_shift_px"] == pytest.approx(3 * base)
    assert all(row["held_at_start_error_px"] >= 0 for row in result["rows"])
