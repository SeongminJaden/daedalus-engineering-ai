import numpy as np

from scripts import screen_app_fiducial_illumination as light


def test_affine_recovers_noiseless_shift_and_lighting():
    for scale in (1, 2, 4):
        fixed = light.fit("corner", scale, 0, False, False)
        affine = light.fit("corner", scale, 0, True, False)
        assert fixed["status"] == affine["status"] == "measured"
        assert np.linalg.norm(affine["error_source_px"]) < 1e-6
        np.testing.assert_allclose(affine["illumination"], [light.GAIN, light.OFFSET], atol=1e-6)
        assert light.fit("flat", scale, 0, True)["status"] == "unresolved"
        assert light.fit("edge", scale, 0, True)["status"] == "unresolved"


def test_paired_noise_is_repeatable():
    assert light.fit("corner", 4, 7, True) == light.fit("corner", 4, 7, True)
    assert light.fit("corner", 4, 7, True) != light.fit("corner", 4, 8, True)
