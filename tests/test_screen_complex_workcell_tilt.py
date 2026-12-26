import json

import numpy as np
import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.screen_complex_workcell_tilt import screen
from scripts.screen_workcell_tilted_bores import section_gap


def test_tilt_envelope_reduces_centered_margin():
    theta = np.linspace(0, 2 * np.pi, 257)
    points = .01 * np.column_stack((np.cos(theta), np.sin(theta)))
    section = (.01 * np.cos(np.pi / 256), np.stack((points[:-1], points[1:]), axis=1))
    centered = section_gap(section, np.zeros(2), 0)
    tilted = section_gap(section, np.array([1e-6, 0]), .15)
    assert centered == pytest.approx(19.247, abs=.01)
    assert tilted < centered
    assert section_gap(section, np.array([.02, 0]), .15) is None


def test_pinned_source_screen_reproduces_report():
    result = screen()
    saved = json.loads((ROOT / "complex-workcell-tilt-v1.json").read_text())
    assert json.loads(json.dumps(result)) == saved
    assert all(row["samples"] == 180 and row["unresolved"] == 0
               for row in result["summaries"])
