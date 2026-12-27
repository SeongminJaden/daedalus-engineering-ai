import numpy as np
import pytest

from scripts.screen_beta_blend_visibility import transmission


def test_two_layers_and_shared_edge_are_not_counted_twice():
    triangle = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]])
    second = triangle + [0, 0, 1]
    triangles = np.concatenate([triangle, triangle, second])
    uv = np.zeros((3, 3, 2))
    alpha = np.full((2, 2), 255)
    rows = transmission(triangles, uv, alpha, [[.2, .2], [2., 2.]], 2, .5)
    assert rows == [dict(layers=2, background=.25), dict(layers=0, background=1.)]
    assert transmission(triangles, uv, alpha, [[.2, .2]], 2, 0)[0]["background"] == 1
    assert transmission(triangles, uv, alpha, [[.2, .2]], 2, 1)[0]["background"] == 0
    with pytest.raises(ValueError):
        transmission(triangles, uv, alpha, [[.2, .2]], 2, float("nan"))
