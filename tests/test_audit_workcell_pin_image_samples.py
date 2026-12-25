import json
from pathlib import Path

import numpy as np
import pytest

from scripts.audit_workcell_pin_image_samples import audit, camera_rays, nearby
from scripts.project_complex_workcell_motion import project


def test_camera_rays_project_to_grid():
    vertices = np.array([[-.1, .6, 0], [.1, .9, .1]])
    eye = np.array([.025, 1.7, .3])
    target = [.025, .78, 0]
    rays = list(camera_rays(vertices, eye, target, 3))
    assert len(rays) == 9
    for xy, ray, in_frame in rays:
        px, _ = project(np.array([eye + ray]), eye, target, [0, 1, 0])
        np.testing.assert_allclose(px[0], xy, atol=1e-9)
        assert in_frame
    with pytest.raises(ValueError):
        list(camera_rays(vertices, eye, size=1))


def test_nearby_retains_crossing_triangle():
    triangles = np.array([[[0, 0, 1], [1, 0, 1], [0, 1, 1]],
                          [[9, 9, 9], [10, 9, 9], [9, 10, 9]]])
    result = nearby(triangles, np.array([0, 0, 0]), np.array([[1, 1, 2]]))
    np.testing.assert_array_equal(result, triangles[:1])


def test_pinned_workcell_image_screen():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-workcell-pin-image-samples-v1.json"
    report = audit()
    assert report == json.loads(path.read_text())
    assert len(report["rows"]) == 12
    for row in report["rows"]:
        assert sum(row[k] for k in ("outside_frame", "target_miss", "occluded", "visible")) == 25
    assert all(r["visible"] == 0 for r in report["rows"] if r["time_s"] == .25 and r["node"] == "pin-01-0")
    assert all(r["visible"] > 0 for r in report["rows"] if r["time_s"] == .5)
