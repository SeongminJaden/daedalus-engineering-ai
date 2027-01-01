import numpy as np
import pytest

from scripts.web_bearing_housing import clearance, read_glb, source


def test_stop_and_seat():
    pytest.importorskip("build123d")
    mesh = read_glb(source())
    np.testing.assert_allclose(clearance(mesh), [-5000, 15, 15], atol=1.1, rtol=0)
    assert np.all(clearance(mesh.apply_translation([0.000020, 0, 0])) < 0)


def test_long_chord_crosses_ring(monkeypatch):
    from types import SimpleNamespace

    angles = np.deg2rad(np.arange(35, 326))
    radii = np.full(len(angles), 31.015)
    radii[[0, -1]] = 36
    points = np.column_stack(
        (radii * np.cos(angles), radii * np.sin(angles), angles * 0)
    )
    edges = np.stack((points, np.roll(points, -1, axis=0)), axis=1) / 1000
    monkeypatch.setattr("trimesh.intersections.mesh_plane", lambda *_: edges)
    mesh = SimpleNamespace(is_volume=True, euler_number=-8)
    expected = (36 * np.cos(angles[0]) - 31) * 1000
    np.testing.assert_allclose(clearance(mesh), expected)
