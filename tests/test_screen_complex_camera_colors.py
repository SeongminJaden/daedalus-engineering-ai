import json

import numpy as np

from scripts import screen_complex_camera_colors as screen
from scripts.check_complex_workcell_bore_resolution import ROOT


def test_uniform_colors_and_visibility_are_independent():
    pos = np.zeros((2, 3))
    a = (pos, np.array([[1., 0., 0., 1.]]*2))
    b = (pos, np.array([[0., 1., 0., 1.]]*2))
    rows = [dict(node="bushing-a", view="front", transitions={
        "visible_to_visible": 4, "visible_to_occluded": 2, "target_miss_to_target_miss": 1})]
    result, = screen.summarize(rows, {"bushing-a": a}, {"bushing-a": b})
    assert result["changed_color_rays"] == 4
    assert result["visibility_transitions"] == {"visible_to_occluded": 2}
    b[1][0, 0] = 1
    result, = screen.summarize(rows, {"bushing-a": a}, {"bushing-a": b})
    assert result["changed_color_rays"] is None


def test_control_reproduces_visible_color_change_without_visibility_change():
    result = screen.control()
    expected = json.loads((ROOT / "complex-camera-color-control-v1.json").read_text())
    assert result == expected
    rows = result["result"]["rows"]
    assert sum(r["changed_color_rays"] or 0 for r in rows) == 68
    assert not any(r["visibility_transitions"] for r in rows)
