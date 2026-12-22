import json
import math

import numpy as np
import pytest

from scripts import workcell_roller_pivot as model


def test_positive_rotation_and_pivot():
    points = np.array([[2., 2.], [3., 2.]])
    np.testing.assert_allclose(model.turn(points, [2., 2.], 90.), [[2., 2.], [2., 3.]])


def test_replay_and_translation_chord():
    doc = json.loads((model.ROOT / "workcell-roller-pivot-v1.json").read_text())
    assert doc == model.study()
    assert doc["peak_vertex_difference_um"] < .15
    assert len(doc["cases"]) == 72
    for row in doc["cases"]:
        angle = math.radians(row["degrees"])
        chord_mm = 2000 * math.hypot(*row["offset_xy_m"]) * math.sin(angle / 2)
        assert row["correct_axis_error_mm"] < .0001
        assert row["wrong_axis_error_mm"] == pytest.approx(chord_mm, abs=.0001)
    for angle, count in ((.05, 21), (1., 23), (90., 23)):
        assert sum(r["wrong_axis_error_mm"] > doc["limit_mm"]
                   for r in doc["cases"] if r["degrees"] == angle) == count
