import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_web_uv_camera as camera


def test_camera_archive_and_seam_visibility():
    report = camera.audit()
    assert report == json.loads(Path("docs/physical_ai/web-uv-camera-v1.json").read_text())
    good = [r for r in report["rows"] if r["mode"] == "attribute_aware"]
    bad = [r for r in report["rows"] if r["mode"] == "position_only"]
    assert all(r["max_rgb_error"] < 1e-6 for r in good)
    assert any(r["changed_pixels"] > 0 for r in bad)
    assert all(r["visible_pixels"] > 0 for r in report["rows"])


def test_invalid_direction():
    with pytest.raises(ValueError):
        camera.render(np.zeros((1, 3, 3)), np.zeros((1, 3, 2)), None, [0, 0, 0])
