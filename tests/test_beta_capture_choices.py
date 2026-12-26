import json
from pathlib import Path

import numpy as np
import pytest

from scripts import choose_web_camera_bushing as web
from scripts import plan_app_stereo_capture as app
from scripts import screen_app_stereo_baselines as stereo

BASE = Path("docs/physical_ai")


def test_web_camera_constrained_choice():
    result = web.audit()
    assert result == json.loads((BASE / "web-camera-bushing-choice-v1.json").read_text())
    assert result["selected"]["grid_m"] == .001
    coarse = result["options"][-1]
    assert coarse["topology_preserved"] and not coarse["camera_pass"] and not coarse["eligible"]


def test_stereo_capture_plan():
    result = app.audit()
    assert result == json.loads((BASE / "app-stereo-capture-plan-v1.json").read_text())
    assert result["selected"]["resolution"] == [2560, 1440]
    assert result["selected"]["baseline_m"] == .5
    assert result["selected"]["within_position_limit"] == 192
    point = stereo.POINTS[0]
    a = stereo.camera.project(stereo.cameras(.2)[0], point)
    b = stereo.camera.project(stereo.resized_cameras(.2, (2560, 1440))[0], point)
    assert np.allclose(b, 2*a)
    with pytest.raises(ValueError):
        stereo.resized_cameras(.2, (1280, 800))
