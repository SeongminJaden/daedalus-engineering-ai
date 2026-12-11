import numpy as np
import pytest
import trimesh

from scripts.recenter_bin_rim import evaluate


def walls(offset, width):
    parts = []
    for axis in (0, 2):
        for sign in (-1, 1):
            dims = [.24, .04, .24]
            dims[axis] = .006
            c = [offset, .806, 0.]
            c[axis] += sign * (width + .006) / 2
            part = trimesh.creation.box(dims)
            part.apply_translation(c)
            parts.append(part)
    return trimesh.util.concatenate(parts)


def test_lateral_shift_can_recover_square_and_reach_bound():
    row = evaluate(walls(.0008, .228), [0, 0])
    assert row["nominal_side_mm"] == pytest.approx(226.4)
    assert row["outcome"] == "admitted"
    assert row["offset_xz_mm"] == pytest.approx([.8, 0])
    assert row["minimum_linf_clearance_mm"] == pytest.approx(.035)
    assert row["upper_linf_clearance_mm"] == pytest.approx(.035)


def test_too_narrow_entrance_has_no_offset_in_search_region():
    row = evaluate(walls(.0008, .227), [0, 0])
    assert row["outcome"] == "excluded_in_search_box"
    lo, hi = row["necessary_offset_xz_intervals_mm"][0]
    assert lo > hi
