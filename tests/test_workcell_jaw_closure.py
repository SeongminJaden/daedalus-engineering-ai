import numpy as np
import pytest

from scripts.workcell_jaw_closure import closure, measure


def faces(offset=0):
    return np.array([[[x+offset, 770, -9], [x+offset, 770, 9], [x+offset, 780, 0]]
                     for x in (-19., 19.)])


def test_shift_and_first_contact():
    centered = closure(faces())
    assert centered["width_mm"] == 38 and centered["first_stroke_mm"] == 9
    moved = closure(faces(.5))
    assert moved["midpoint_mm"] == .5
    assert moved["first_stroke_mm"] == 8.5
    assert moved["independent_contact_gap_ms"] == 100


def test_vertical_descent_and_finite_height():
    high = faces() + [0, 90, 0]
    assert closure(np.vstack([faces(), high])) == closure(faces())
    assert closure(np.vstack([faces(), high+[9, 0, 0]]))["status"] == "descent_blocked"
    assert closure(high)["status"] == "missing_opposed_surfaces"


def test_clipped_support_between_vertices():
    ramp = np.array([[19, 770, 0], [25, 770, 12], [19, 780, 0]])
    assert closure(np.vstack([faces(), [ramp]]))["width_mm"] == pytest.approx(41)


def test_world_coordinates():
    rows = measure((faces(.5)+[400, 0, -550])/1000)
    assert rows["bushing-1-2"]["midpoint_mm"] == .5
    assert sum(row["status"] == "opposed" for row in rows.values()) == 1
