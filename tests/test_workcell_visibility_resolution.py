import numpy as np
import pytest

from scripts.audit_web_scene_raster import GRID, raster


def test_explicit_grid_preserves_default_and_validates_bounds():
    vertices = np.array([[0., 0., 1.], [48., 0., 2.], [0., 32., 4.]])
    parts = {"target": (vertices, np.array([[0, 1, 2]]))}
    bounds, labels = (np.array([0., 0.]), np.array([48., 32.])), {"target": 1}
    a, b = raster(parts, bounds, labels), raster(parts, bounds, labels, GRID)
    assert np.array_equal(a[1], b[1]) and np.array_equal(a[0], b[0])
    assert len(raster(parts, bounds, labels, (96, 64))[1]) == 96*64
    with pytest.raises(ValueError, match="grid"):
        raster(parts, bounds, labels, (193, 128))


def test_registered_resolution_controls():
    from scripts.study_workcell_visibility_resolution import audit, GRIDS

    result = audit()
    assert len(result["rows"]) == 2 * 2 * len(GRIDS) * 2
    for row in result["rows"]:
        assert 0 <= row["retained_cells"] <= row["source_cells"]
        assert 0 <= row["source_coverage"] <= 1
        if row["control"] == "frozen":
            assert row["retained_fraction"] == 0
        else:
            assert .97 < row["retained_fraction"] < 1
