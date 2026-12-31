import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from scripts.check_workcell_frames import compare


def test_workcell_marker_controls():
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)

    def frame(tag, dx=0):
        image = np.full((1080, 1920), 255, np.uint8)
        image[400:528, 800+dx:928+dx] = cv2.aruco.generateImageMarker(dictionary, tag, 128)
        return image

    source = frame(17)
    blank = np.full_like(source, 255)
    assert compare(source, frame(17, 5))["views"]["oblique"]["center_shift_px"] == [5, 0]
    assert compare(source, frame(18))["counts"]["wrong_id"] == 1
    assert compare(source, blank)["counts"]["missed"] == 1
    assert compare(blank, source)["retention_rate"] is None
    with pytest.raises(ValueError):
        compare(source, blank[:-1])
