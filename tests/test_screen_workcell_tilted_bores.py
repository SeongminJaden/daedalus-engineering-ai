import json
from pathlib import Path

import numpy as np
import pytest

from scripts.screen_workcell_tilted_bores import screen, section_gap


def test_offset_and_tilt_envelope():
    square = np.array([[[-.01, -.01], [.01, -.01]], [[.01, -.01], [.01, .01]],
                       [[.01, .01], [-.01, .01]], [[-.01, .01], [-.01, -.01]]])
    section = (.01, square)
    assert section_gap(section, np.zeros(2), 0) == pytest.approx(20)
    assert section_gap(section, np.array([.0001, 0]), 0) == pytest.approx(-80)
    assert section_gap(section, np.zeros(2), .1) < 20
    assert section_gap(section, np.array([.02, 0]), 0) is None


def test_registered_source_screen():
    result = screen()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-tilted-bore-screen-v1.json"
    assert result == json.loads(path.read_text())
    rows = result["summary"]
    assert all(r["unresolved"] == 0 for r in rows)
    assert rows[0]["nonpositive_bounds"] == 0
    assert rows[-1]["nonpositive_bounds"] > 0
    assert rows[-1]["worst"]["clearance_lower_um"] < 0
