import numpy as np
import pytest

from scripts import tag_turn_decode as study


def test_frame_pixel_centers_and_foreground_depth():
    camera = dict(width=4,height=4)
    pixels = np.array([[1,2],[3,4]], dtype=np.uint8)
    args = camera,np.array([1,1]),2*np.eye(2),pixels
    assert np.array_equal(study.frame(*args)[1:3,1:3],pixels)
    result = study.frame(*args, np.array([[1,0],[2,4]]))
    assert np.all(result[:,1]==64)
    assert result[:,2].tolist()==[200,2,4,200]


def test_guarded_recognition():
    cv = pytest.importorskip("cv2")
    if cv.__version__ != "4.11.0":
        pytest.skip("Archived detector uses OpenCV 4.11.0")
    rows = study.report()["views"]
    assert all(v["clear"] == [[17]]*9 for v in rows)
    assert [r["guarded"].count([17]) for r in rows] == [0,4,9]
