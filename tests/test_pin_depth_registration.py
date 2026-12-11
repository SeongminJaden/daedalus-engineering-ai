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


def test_depth_bound_uses_row_maximum_and_ninth_largest_vote():
    from scripts.measure_pin_inspection_offset import depth_margins, REFERENCE_COLUMNS

    image = np.full((48, 48), .800)
    image[:, REFERENCE_COLUMNS] = .7599
    image[:, REFERENCE_COLUMNS[0]] = .780
    image[19:29, REFERENCE_COLUMNS] = .750
    roi = image[22:26, 22:26]
    roi[:] = np.array([.740] * 7 + [.765] + [.790] * 8).reshape(4, 4)
    margins = depth_margins(image, 24, 24)
    np.testing.assert_allclose([margins["reference_row_mm"], margins["pin_vote_mm"]], [10, 5])
    assert (roi - .00499 > .760).sum() == 9
    assert (roi - .00501 > .760).sum() == 8


def test_partial_vote_abstains_when_completions_can_disagree():
    from scripts.measure_pin_inspection_offset import partial_vote

    for high in range(17):
        for low in range(17 - high):
            unknown = 16 - high - low
            roi = np.array([.800] * high + [.760] * low + [np.nan] * unknown).reshape(4, 4)
            decision, budget = partial_vote(roi)
            completions = {high + extra >= 9 for extra in range(unknown + 1)}
            assert decision is (completions.pop() if len(completions) == 1 else None)
            if decision is not None:
                supporters = np.flatnonzero(roi.ravel() == (.800 if decision else .760))
                roi.ravel()[supporters[:budget]] = np.inf
                assert partial_vote(roi)[0] is decision
                roi.ravel()[supporters[budget]] = -np.inf
                assert partial_vote(roi)[0] is None
