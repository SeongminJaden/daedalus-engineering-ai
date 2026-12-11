"""Analytical pixel coverage checks for the local atlas control."""
import numpy as np
import pytest

from scripts.marker_atlas_control import weights


@pytest.mark.parametrize("method", ["point", "area"])
def test_aligned_pixels_preserve_each_sample(method):
    np.testing.assert_array_equal(weights(3, 0, 3, 3, method), np.eye(3))


def test_area_conserves_ink_at_fractional_boundaries():
    w = weights(4, .75, 3.25, 2, "area")
    np.testing.assert_allclose(w, [[.25, 0], [1, 0], [0, 1], [0, .25]])
    np.testing.assert_allclose(w.sum(axis=0), [1.25, 1.25])
    np.testing.assert_array_equal(weights(4, .75, 3.25, 2, "point"),
                                  [[0, 0], [1, 0], [0, 1], [0, 0]])
