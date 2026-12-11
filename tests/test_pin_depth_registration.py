import numpy as np

from scripts.measure_pin_inspection_offset import register_rows


def test_reference_band_recenters_without_reading_target_pixels():
    height = np.full((48, 48), .800)
    height[15:25] = .740
    height[:, 22:26] = .810
    assert register_rows(height, 24) == 20
    height[:, 22:26] = .740
    assert register_rows(height, 17) == 20


def test_clipped_split_and_missing_reference_returns_abstain():
    height = np.full((48, 48), .800)
    height[8:18] = .740
    assert register_rows(height, 24) is None
    height[8:18] = .800
    height[16:19] = height[22:24] = .740
    assert register_rows(height, 24) is None
    height[19:22] = .740
    height[21, 7] = -np.inf
    assert register_rows(height, 24) is None
