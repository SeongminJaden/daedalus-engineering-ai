import pytest

from scripts.compare_workcell_camera_exposure import control, checked_tracks
from scripts.prepare_complex_workcell_motion import build
from scripts.prepare_animated_slide import parse, encode


def test_identical_and_frozen_controls():
    result = control()
    assert result["identical"]["sampled"] == result["frozen"]["sampled"] == 24
    assert result["identical"]["max_centroid_error_px"] == 0
    assert result["identical"]["max_absolute_rms_difference_px"] == 0
    assert result["frozen"]["max_centroid_error_px"] > 10
    assert result["frozen"]["max_absolute_rms_difference_px"] > 0


def test_unsupported_animated_rotation_is_rejected():
    animated, _ = build()
    doc, binary = parse(animated)
    doc["animations"][0]["channels"][0]["target"]["path"] = "rotation"
    with pytest.raises(ValueError, match="Unsupported animation"):
        checked_tracks(encode(doc, binary))
