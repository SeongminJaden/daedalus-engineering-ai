import numpy as np
import pytest

from scripts import screen_3dgs_camera_calibration as camera
from scripts import screen_3dgs_stereo_correspondence as study


def test_paired_synthetic_match_and_swap():
    report = study.audit()
    assert report["rows"]["identity"]["max_sampson_px"] < 1e-8
    assert report["identity_max_reconstruction_error_mm"] < 1e-6
    assert report["rows"]["swapped"]["over_1px"] == 2
    assert report["rows"]["swapped"]["witness_indices"] == sorted(report["swapped_indices"])
    assert report["along_line_control"]["sampson_px"] < 1e-8
    assert report["along_line_control"]["reconstruction_error_mm"] > 1
    assert not report["service_result_verified"]


def test_degenerate_camera_and_invalid_matches():
    first = camera.RIG["cameras"][0]
    with pytest.raises(ValueError, match="baseline"):
        study.fundamental(first, first, camera.RIG)
    with pytest.raises(ValueError, match="matched"):
        study.sampson_pixels(np.zeros((2, 2)), np.zeros((1, 2)), np.eye(3))
