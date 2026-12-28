import numpy as np
import pytest

from scripts.check_process_elbow import bounds, centers, measure
from scripts.web_process_elbow import build, path


def test_drawing_and_export():
    points = centers()
    reference = [np.asarray(path(t)) * 1000 for t in np.linspace(0, 1, len(points))]
    np.testing.assert_allclose(points, reference, atol=1e-6)
    result = measure(build())
    assert result["radius_19_clear"] and result["radius_21_intersects"]
    assert result["min_distance_mm"][1] <= 20.001


def test_mid_bend_obstruction_and_missing_surface():
    points = centers()
    panels = points[:, None, :] + np.array([[-2, -2, 20], [2, -2, 20], [0, 2, 20]])
    assert bounds(panels)[0] > 19
    panels[len(points) // 2] -= [0, 0, 20]
    assert bounds(panels)[1] < 1e-6
    with pytest.raises(ValueError, match="registration"):
        bounds(panels + 100)
