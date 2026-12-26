import json

import numpy as np
import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.screen_complex_pin_ellipse import ellipse_margin, screen
from scripts.screen_workcell_tilted_bores import section_gap


def test_ellipse_distinguishes_conservative_false_alarm():
    points = np.array([[-.02, -.01], [.02, -.01], [.02, .01], [-.02, .01], [-.02, -.01]])
    section = (.01, np.stack((points[:-1], points[1:]), axis=1))
    offset = np.zeros(2)
    direction = np.array([1., 0.])
    assert ellipse_margin(section, offset, 0, direction) == pytest.approx(20)
    assert section_gap(section, offset, 10) < 0
    assert ellipse_margin(section, offset, 10, direction) == pytest.approx(20)
    with pytest.raises(ValueError):
        ellipse_margin(section, offset, 10, [2, 0])


def test_source_report_reproducible():
    result = screen()
    saved = json.loads((ROOT / "complex-pin-ellipse-v1.json").read_text())
    assert result == saved
    for case in result["cases"]:
        assert all(s["unresolved"] == 0 for s in case["summaries"])
        assert all(s["nonpositive_ellipse"] <= s["nonpositive_circular"] for s in case["summaries"])
