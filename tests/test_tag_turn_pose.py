import numpy as np
import pytest

from scripts import tag_turn_pose as pose


def test_directed_angle_and_invalid_detections():
    assert pose.delta(-179, 179) == 2
    assert pose.delta(179, -179) == -2
    assert pose.observed([17], [np.array([[1, 0], [1, 1], [0, 1], [0, 0]])]) == 90
    for ids in ([], [18], [17, 17]):
        assert pose.delta(pose.observed(ids, []), 0) is None
    with pytest.raises(ValueError):
        pose.angle([0, 0])


def test_same_id_different_orientation():
    cv = pytest.importorskip("cv2")
    if cv.__version__ != "4.11.0":
        pytest.skip("Archived detector uses OpenCV 4.11.0")
    rows = pose.report()["frames"]
    assert len(rows) == 9
    for row in rows:
        for key in ("linear", "step"):
            tag = row[key]
            assert tag["ids"] == [17]
            assert abs(pose.delta(tag["detected_deg"], tag["projected_deg"])) < .35
        expected = 15 if row["time_s"] in (.375, .625, .875) else 0
        assert row["step_minus_linear_projected_deg"] == pytest.approx(expected, abs=1e-6)
        assert row["step_minus_linear_detected_deg"] == pytest.approx(expected, abs=.12)
