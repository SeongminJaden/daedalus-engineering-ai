import pytest

from scripts import study_gate_tag_camera as camera


def test_registered_camera_controls():
    results = camera.controls()
    for key in ("identity", "subdivided", "blank", "shifted_uv"):
        rows = results[key]["rows"]
        assert [r["pixels"] for r in rows] == [[100,100], [50,50], [25,25]]
        assert all(r["minimum_coverage"] == r["source_minimum_coverage"] == 1 for r in rows)
        if key in ("identity", "subdivided"):
            assert all(r["mean_rgb_error"] < .01 for r in rows)
        else:
            assert all(r["mean_rgb_error"] > 40 for r in rows)
    assert results["blank"]["rows"][0]["output_luminance_std"] == 0


def test_unregistered_distance_rejected():
    with pytest.raises(ValueError, match="outside registered"):
        camera.image(None, 10, None)
