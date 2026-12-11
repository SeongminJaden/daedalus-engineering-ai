"""Controls for a fixed-axis probe through a polygonal annulus."""
import numpy as np
import pytest

from scripts.measure_workcell_bores import radius_mm


def test_bore_uses_edges_and_fixed_axis():
    t = np.arange(128) * np.pi / 64
    unit = np.column_stack((np.cos(t), np.sin(t)))
    ring = np.vstack((unit, unit[0]))
    profiles = [.010 * ring, .019 * ring]
    assert radius_mm(profiles, np.zeros(2)) == pytest.approx(10 * np.cos(np.pi / 128))
    assert radius_mm(profiles, np.array([.0001, 0])) == pytest.approx(9.9 * np.cos(np.pi / 128))
    assert radius_mm(profiles[:1], np.zeros(2)) is None
    assert radius_mm([profiles[0][:-1], profiles[1]], np.zeros(2)) is None
    assert radius_mm(profiles, np.array([.011, 0])) is None


def test_shifted_square_and_shared_axis_across_heights():
    pytest.importorskip("scipy")
    from scripts.measure_workcell_bores import recenter

    square = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.], [-1., -1.]])
    outer = .02 * square
    left = [.01 * square - [.001, 0], outer]
    right = [.01 * square + [.001, 0], outer]
    one = recenter([right], np.zeros(2))
    assert one["fixed_mm"] == pytest.approx(9)
    assert one["offset_xz_mm"] == pytest.approx([1, 0])
    assert one["achieved_mm"] == pytest.approx(10)
    both = recenter([right, left], np.zeros(2))
    assert both["upper_mm"] == pytest.approx(9)
    assert both["achieved_mm"] == pytest.approx(9)
    assert recenter([left, []], np.zeros(2)) is None


def test_notch_is_not_filled_by_the_convex_upper_bound():
    pytest.importorskip("scipy")
    from scripts.measure_workcell_bores import recenter

    inner = np.array([[-10., -10.], [10., -10.], [10., 10.], [0., 6.],
                      [-10., 10.], [-10., -10.]]) / 1000
    result = recenter([[inner, inner * 2]], np.zeros(2))
    assert result["upper_mm"] == pytest.approx(10)
    assert result["achieved_mm"] == pytest.approx(6)


def test_bounded_gauge_search_checks_notched_segments():
    pytest.importorskip("scipy")
    from scripts.measure_workcell_bores import search_gauge

    inner = np.array([[-10., -10.], [10., -10.], [10., 10.], [0., 6.],
                      [-10., 10.], [-10., -10.]]) / 1000
    pair = [inner, inner * 2]
    origin = np.zeros(2)
    admitted = search_gauge([pair], origin, 7.5)
    assert admitted["outcome"] == "admitted"
    witness = np.array(admitted["witness_offset_xz_mm"]) / 1000
    assert radius_mm(pair, witness) == pytest.approx(admitted["achieved_mm"])
    assert admitted["achieved_mm"] >= 7.5
    assert search_gauge([pair], origin, 9)["outcome"] == "excluded"
    limited = search_gauge([pair], origin, 7.5, max_boxes=1)
    assert (limited["outcome"], limited["boxes"]) == ("unresolved", 1)
    assert search_gauge([[]], origin, 9) is None
    with pytest.raises(ValueError, match="positive finite"):
        search_gauge([pair], origin, np.nan)
