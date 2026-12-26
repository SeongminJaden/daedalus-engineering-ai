import json
from pathlib import Path

import pytest

from scripts import screen_app_gripper_closing as gripper
from scripts import screen_web_channel_capture_window as camera


def test_closing_requires_pose_specific_strokes():
    report = gripper.audit()
    assert report == json.loads(Path("docs/physical_ai/app-gripper-closing-screen-v1.json").read_text())
    assert sum(c["fixed"]["bilateral_projection_pass"] for c in report["cases"]) == 1
    assert all(c["independent"]["bilateral_projection_pass"] for c in report["cases"])
    assert sum(c["insertion_margin_pass"] for c in report["cases"]) == 7
    assert not gripper.assess([3., 1.], [3., 1.])["travel_within_bound"]
    assert not gripper.assess([.1, .5], [.5, .5])["bilateral_projection_pass"]
    with pytest.raises(ValueError):
        gripper.distances([], 38., 0.)
    with pytest.raises(ValueError):
        gripper.distances([{"intervals_x_m": [[-.001, .001]]}], 38., 0.)


def test_camera_window_reproduction_and_gaps():
    report = camera.audit()
    assert report == json.loads(Path("docs/physical_ai/web-channel-capture-window-v1.json").read_text())
    assert report["lost_times_s"] == []
    assert report["added_times_s"] == [.34375]
    assert camera.windows([0, 1, 2, 3], [0, 2, 3]) == [[0], [2, 3]]
    with pytest.raises(ValueError):
        camera.windows([0, 1], [2])
