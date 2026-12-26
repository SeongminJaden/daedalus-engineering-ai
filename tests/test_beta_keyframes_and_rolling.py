import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_app_rolling_shutter as shutter
from scripts import screen_web_keyframe_reduction as keys

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_keyframe_screen_reproduces_and_nonuniform_grid_matters():
    report = keys.audit()
    assert report == json.loads((ROOT / "web-keyframe-reduction-v1.json").read_text())
    rows = {r["mode"]: r for r in report["rows"]}
    assert rows["uniform_5"]["passes"] and rows["uniform_9"]["passes"]
    assert not rows["uniform_4"]["passes"] and not rows["uniform_6"]["passes"]
    assert rows["minimum_original_knots"]["passes"]
    assert set(rows["minimum_original_knots"]["keys"].values()) == {5}


def test_deviation_includes_unshared_reference_knots():
    reference = ("linear", np.array([0., .25, 1.]), np.array([[0., 0, 0], [.01, 0, 0], [0., 0, 0]]))
    flat = ("linear", np.array([0., 1.]), np.zeros((2, 3)))
    assert keys.deviation(reference, flat) == dict(max_error_mm=10., worst_time_s=.25)
    times, _ = keys.minimal_knots(reference, .1)
    assert len(times) == 3
    with pytest.raises(ValueError):
        keys.minimal_knots(reference, -1)


def test_rolling_shutter_reproduces_and_oracle_removes_bias():
    report = shutter.audit()
    assert report == json.loads((ROOT / "app-rolling-shutter-v1.json").read_text())
    rows = {(r["direction"], r["mode"], r["readout_s"]): r for r in report["rows"]}
    assert rows["lateral", "same_direction", 0.]["passes"]
    assert not rows["lateral", "opposed", .04]["passes"]
    assert rows["lateral", "opposed", .04]["result"]["global_shutter_assumption"]["rotation_deg"] > .5
    assert all(r["result"]["exact_row_time_oracle"]["center_mm"] < 1e-7 for r in rows.values())
    with pytest.raises(ValueError):
        shutter.evaluate(b"", [], [0, 0, 0], -1., (1, 1))
