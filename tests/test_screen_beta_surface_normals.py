import numpy as np
import pytest
from scripts.screen_beta_surface_normals import measure

V = np.array([[0., 0., 0.], [1., 0., 1.], [0., 1., 0.]])
F = np.array([[0, 1, 2]])


def test_inverse_transpose_matches_transformed_geometry():
    identity = measure(V, F, np.eye(3))
    assert identity["max_direct_transform_angle_deg"] < 1e-10
    affine = measure(V, F, np.diag([2., 1., 1.]))
    assert affine["max_inverse_transpose_vector_error"] < 1e-12
    assert affine["max_direct_transform_angle_deg"] > 30
    assert any(r["area_weighted_lambert_mae"] > 0 for r in affine["lights"])


def test_reflection_and_degenerate_faces_are_rejected():
    with pytest.raises(ValueError):
        measure(V, F, np.diag([-1., 1., 1.]))
    with pytest.raises(ValueError):
        measure(V, np.array([[0, 0, 1]]), np.eye(3))
