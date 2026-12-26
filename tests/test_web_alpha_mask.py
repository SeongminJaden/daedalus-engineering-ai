import numpy as np
import pytest

from scripts.screen_web_alpha_mask import audit, coverage, sample_repeat


def test_alpha_threshold_and_opaque():
    a = np.array([0., .5, 1.])
    assert coverage(a, "MASK").tolist() == [False, True, True]
    assert coverage(a, "MASK", factor=.5).tolist() == [False, False, True]
    assert coverage(a, "OPAQUE").all()
    with pytest.raises(ValueError):
        coverage(a, "BLEND")


def test_synthetic_apertures():
    r = audit()["rows"]
    assert r["MASK"]["discarded"] > 0
    assert r["OPAQUE"]["discarded"] == 0
    assert r["MASK"]["samples"] == r["OPAQUE"]["samples"]


def test_bilinear_repeat_at_texture_boundary():
    pixels = np.array([[0., 255.]])
    np.testing.assert_allclose(sample_repeat(pixels, np.array([[0., .5], [1., .5], [.25, .5]])),
                               [127.5, 127.5, 0.])
