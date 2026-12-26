import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_app_stereo_calibration_drift as drift

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def eye(cam):
    return -np.asarray(cam["R"]).T @ np.asarray(cam["t"])


def test_drift_preserves_rotation_pivot_and_baseline_orientation():
    cam = drift.timing.layout.cameras(drift.timing.layout.LAYOUTS["front"])[1]
    yaw = drift.displaced_camera(cam, "world_yaw_deg", .1)
    shifted = drift.displaced_camera(cam, "baseline_x_mm", 1.)
    np.testing.assert_allclose(eye(yaw), eye(cam), atol=1e-12)
    np.testing.assert_allclose(eye(shifted)-eye(cam), [.001, 0, 0], atol=1e-12)
    np.testing.assert_allclose(shifted["R"], cam["R"], atol=1e-12)
    with pytest.raises(ValueError):
        drift.displaced_camera(cam, "unknown", 1.)


def test_calibration_screen_reproduces_and_exact_oracle_removes_bias():
    result = drift.audit()
    assert result == json.loads((ROOT / "app-stereo-calibration-drift-v1.json").read_text())
    rows = {(r["kind"], r["drift"]):r for r in result["rows"]}
    assert rows["baseline_x_mm", 1.]["passes"]
    assert not rows["baseline_x_mm", 2.]["passes"]
    assert rows["world_yaw_deg", .05]["passes"]
    assert not rows["world_yaw_deg", .1]["passes"]
    assert all(r["result"]["exact_calibration_oracle"]["center_mm"] < 1e-7 for r in rows.values())
