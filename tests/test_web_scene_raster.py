import json
from pathlib import Path

import numpy as np

from scripts.audit_web_scene_raster import controls, raster


def test_raster_perspective_depth_and_occlusion():
    vertices = np.array([[0., 0., 1.], [48., 0., 2.], [0., 32., 4.]])
    faces = np.array([[0, 1, 2]])
    behind = vertices.copy()
    behind[:, 2] *= 2
    depth, owner = raster({"front": (vertices, faces), "rear": (behind, faces)},
                          (np.array([0., 0.]), np.array([48., 32.])), {"front": 1, "rear": 2})
    expected = 1 / ((1-.5/48-.5/32) + (.5/48)/2 + (.5/32)/4)
    assert np.isclose(depth[0], expected)
    assert owner[0] == 1
    assert owner[-1] == -1


def test_scene_controls_reproduce_and_expose_grid_limit():
    result = controls()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-scene-raster-controls-v1.json"
    assert result == json.loads(path.read_text())
    for view in ("original", "elevated"):
        assert result["identity"]["views"][view]["changed_instances"] == 0
        assert "pin-00-0" in result["omitted_pin"]["missing_nodes"]
        assert result["omitted_pin"]["views"][view]["changed_instances"] == 0
        assert result["omitted_roller"]["views"][view]["changed_instances"] > 0
