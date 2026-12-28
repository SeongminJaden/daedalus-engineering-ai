import numpy as np
import pytest

from scripts import tag_turn_registration as study


def test_corner_centers_border_and_vertical_origin():
    corners = [np.array([[9.5, 9.5], [89.5, 9.5], [89.5, 89.5], [9.5, 89.5]])]
    assert study.locate([17], corners, [.23, .37]) == pytest.approx([23, 63])
    for ids in ([], [16], [17, 17]):
        assert study.locate(ids, [], [.5, .5]) is None


def test_stationary_center_does_not_bound_material_point():
    cv = pytest.importorskip("cv2")
    if cv.__version__ != "4.11.0":
        pytest.skip("Archived detector uses OpenCV 4.11.0")
    rows = study.report()["frames"]
    assert len(rows) == 9
    for row in rows:
        a, b = row["linear"], row["step"]
        assert a["center_error_mm"] < .11 and b["center_error_mm"] < .11
        assert a["landmark_error_mm"] < .33
        if row["time_s"] in (.375, .625, .875):
            assert 7.69 < b["landmark_error_mm"] < 7.90
        else:
            assert a == b
