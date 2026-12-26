import json
from pathlib import Path

import pytest

from scripts import audit_web_bushing_camera as web
from scripts import screen_app_stereo_baselines as app

BASE = Path("docs/physical_ai")


def test_web_bushing_visibility_controls():
    result = web.controls()
    assert result == json.loads((BASE / "web-bushing-camera-controls-v1.json").read_text())
    for row in result["packed"]["rows"]:
        assert sum(row["transitions"].values()) == web.GRID**2
        assert all(k.split("_to_")[0] == k.split("_to_")[1] for k in row["transitions"])
    shifted = result["shifted"]["rows"][0]["transitions"]
    assert shifted["visible_to_target_miss"] > 0


def test_stereo_baselines_and_zero_noise():
    result = app.audit()
    assert result == json.loads((BASE / "app-stereo-baseline-screen-v1.json").read_text())
    assert result["smallest_passing_baseline_m"] is None
    assert result["rows"][-1]["max_position_error_mm"] < result["rows"][0]["max_position_error_mm"]
    assert app.evaluate(.2, 0)["max_position_error_mm"] < 1e-7
    with pytest.raises(ValueError):
        app.evaluate(0)
    with pytest.raises(ValueError):
        app.evaluate(.2, -1)
