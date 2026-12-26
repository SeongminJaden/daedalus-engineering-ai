import numpy as np

from scripts import screen_app_fiducial_saturation as study


def test_clipping_aware_noiseless_control():
    for scale in (1, 2, 4):
        aware = study.fit("corner", scale, 0, True, False)
        naive = study.fit("corner", scale, 0, False, False)
        assert aware["status"] == naive["status"] == "measured"
        assert 0 < aware["saturated_fraction"] < 1
        assert np.linalg.norm(aware["error_source_px"]) < 1e-6
        assert np.linalg.norm(naive["error_source_px"]) > 1e-3


def test_unobservable_patches_and_seed_repeatability():
    for clipped in (False, True):
        assert study.fit("flat", 4, 0, clipped)["status"] == "unresolved"
        assert study.fit("edge", 4, 0, clipped)["status"] == "unresolved"
    assert study.fit("corner", 4, 7, True) == study.fit("corner", 4, 7, True)
