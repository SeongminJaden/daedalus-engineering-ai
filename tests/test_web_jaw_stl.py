import numpy as np
import pytest

from scripts.check_web_jaw_stl import compare, reference


def test_baked_match_and_reflection_without_winding_repair():
    t = np.roll(reference()[::-1], 1, axis=1)
    normals = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    correct = compare(t, normals)
    assert correct['left']['inward_pad_mm2'] == pytest.approx(120)
    assert correct['right']['volume_mm3'] == pytest.approx(3720)
    right = t[:, 0, 0] > 0
    t[right] = t[right, ::-1]
    broken = compare(t, normals)
    assert broken['left'] == correct['left']
    assert broken['right']['reversed'] == broken['right']['normal_errors'] == 20
    assert broken['right']['inward_pad_mm2'] == 0
    assert broken['right']['volume_mm3'] == pytest.approx(-3720)


@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf])
def test_nonfinite_facet_normal(value):
    triangles = reference()
    normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    normals[0, 0] = value
    with pytest.raises(ValueError, match='Invalid STL facet normals'):
        compare(triangles, normals)
