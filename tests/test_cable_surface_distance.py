"""Analytical nearest-feature controls for separated triangles."""
import numpy as np
import pytest

from scripts.measure_cable_surface_distance import closest_features


def test_skew_edges_have_interior_witnesses():
    a = np.array([[-2., 0., 0.], [2., 0., 0.], [0., 0., -1.]])
    b = np.array([[0., -2., 3.], [0., 2., 3.], [0., 0., 5.]])
    d, bound, kind, p, q = closest_features(a, b)
    assert d == pytest.approx(3.) and bound == pytest.approx(3.)
    assert kind == "edge-edge"
    assert np.allclose(p, [0, 0, 0]) and np.allclose(q, [0, 0, 3])
    assert np.linalg.norm(a[:, None, :] - b, axis=2).min() > d


def test_vertex_to_face_after_rigid_rotation_and_reversal():
    a = np.array([[-2., -2., 0.], [2., -2., 0.], [0., 2., 0.]])
    b = np.array([[0., 0., 1.], [.3, .2, 2.], [.1, .2, 3.]])
    transform, _ = np.linalg.qr(np.array([[1., 2., 3.], [2., -1., .5], [4., 0., 2.]]))
    shift = [.52, 1.32, -.24]
    d, bound, kind, p, q = closest_features(b @ transform + shift, a @ transform + shift)
    assert d == pytest.approx(1.) and bound == pytest.approx(1.)
    assert kind == "vertex-face"
    assert np.allclose(p, b[0] @ transform + shift) and np.allclose(q, shift)
