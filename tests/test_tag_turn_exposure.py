import numpy as np
import pytest

from scripts import tag_turn_exposure as study


def test_centered_shutter_symmetry():
    args = (dict(width=32, height=32), np.array([6, 6]), 20*np.eye(2),
            np.arange(100, dtype=np.uint8).reshape(10, 10), None)
    original = study.integrate(*args, 0, 1)
    assert np.array_equal(study.integrate(*args, 20, 1), original)
    blurred = study.integrate(*args, 20, 9)
    assert np.array_equal(blurred, study.integrate(*args, -20, 9))
    assert not np.array_equal(blurred, original)
    with pytest.raises(ValueError):
        study.integrate(*args, 20, 0)


def test_sampling_sensitivity_survives_successful_decode():
    cv = pytest.importorskip("cv2")
    if cv.__version__ != "4.11.0":
        pytest.skip("Archived detector uses OpenCV 4.11.0")
    rows = study.report()["frames"]
    assert len(rows) == 44 and all(r["ids"] == [17] for r in rows)

    def errors(duration, n):
        return np.array([r["error_deg"] for r in rows
                         if r["exposure_s"] == duration and r["samples"] == n])

    assert np.allclose(errors(1/30, 27), errors(1/30, 81))
    assert max(abs(errors(1/30, 81))) < 1
    assert max(abs(errors(1/15, 27) - errors(1/15, 81))) > 4
    assert min(abs(errors(1/8, 81))) > 4
