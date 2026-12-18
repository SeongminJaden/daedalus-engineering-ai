import numpy as np
import pytest
import trimesh

from scripts.surface_ball_probe import first_touch, probe


def test_plane_face_and_reversed_winding():
    plane = np.array([[[-3., -3., -1.5], [3., -3., 1.5], [0., 3., 0.]]])
    for triangle in (plane, plane[:, ::-1]):
        assert first_touch(triangle, [.1, 0], .25) == pytest.approx(.05+.25*np.sqrt(1.25))


def test_edge_and_vertex_support():
    triangle = np.array([[[0., 0., 0.], [2., 0., 0.], [0., 2., 0.]]])
    assert first_touch(triangle, [1., -.6], 1.) == pytest.approx(.8)
    assert first_touch(triangle, [-.3, -.4], 1.) == pytest.approx(np.sqrt(.75))
    with pytest.raises(ValueError, match="missed"):
        first_touch(triangle, [5., 5.], 1.)
    with pytest.raises(ValueError, match="digest"):
        probe(b"changed", "wrong")


def test_first_touch_independent_distance_check():
    mesh = trimesh.Trimesh(vertices=[[0., 0., 0.], [1., 0., .1], [1., 1., 0.], [0., 1., .5]],
                           faces=[[0, 1, 2], [0, 2, 3]], process=False)
    for xy in ([.4, .6], [.8, .1], [.4, .4], [1.05, -.1]):
        height = first_touch(mesh.triangles, xy, .2)
        _, distances, _ = trimesh.proximity.closest_point_naive(mesh, [[*xy, height+d] for d in [-1e-5, 0., 1e-5]])
        assert distances[0] < .2 < distances[2]
        assert distances[1] == pytest.approx(.2, abs=1e-10)
