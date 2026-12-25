import json
from pathlib import Path

import numpy as np
import pytest

from scripts.bound_web_pin_pair_sweep import bound, surface_gap
from scripts.prepare_complex_workcell_motion import build


def test_triangle_interior_and_crossing_bound():
    a = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
    b = np.array([[[.2, .2, -1.], [.2, .2, 1.], [.8, .2, 1.]]])
    assert surface_gap(a, b) == 0
    assert surface_gap(a, a + [0, 0, 2]) == pytest.approx(2)
    from scripts.bound_web_screen_sweep import interval_bound
    assert interval_bound(2, 2, 4) == 0


def test_source_bounds_and_refinement():
    source, _ = build()
    result = bound(source)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-pin-pair-sweep-v1.json"
    assert result == json.loads(path.read_text())
    assert result["minimum_lower_bound_mm"] == pytest.approx(27.155831, abs=1e-5)
    refined = bound(source, 2)
    assert refined["minimum_lower_bound_mm"] >= result["minimum_lower_bound_mm"]
    assert len(refined["intervals"]) == 8


def test_pair_budget_and_subdivision_validation():
    with pytest.raises(ValueError):
        surface_gap(np.empty((0, 3, 3)), np.empty((0, 3, 3)))
    with pytest.raises(ValueError):
        bound(build()[0], 3)
