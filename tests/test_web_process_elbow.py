import io

import numpy as np
import pytest
import trimesh

from scripts import web_process_elbow as elbow


def test_path_and_constant_speed():
    np.testing.assert_allclose(elbow.path(0), [-.012, 0, 0])
    np.testing.assert_allclose(elbow.path(1), [.075, .087, 0])
    xyz = np.array([elbow.path(t) for t in np.linspace(0, 1, 1001)])
    np.testing.assert_allclose(np.linalg.norm(np.diff(xyz, axis=0), axis=1),
                               elbow.LENGTH_M / 1000, rtol=1e-6)
    for t in [-1, 1.1, np.nan]:
        with pytest.raises(ValueError):
            elbow.path(t)


def test_export_topology_and_open_bolt_passages():
    blob = elbow.build()
    assert blob == elbow.build()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=True)
    assert len(scene.geometry) == 5
    for mesh in scene.geometry.values():
        assert mesh.is_volume
    for name in ["Machined steel inlet", "Machined steel outlet"]:
        mesh = scene.geometry[name]
        # A pipe bore plus eight through bolt holes gives genus nine.
        assert mesh.euler_number == -16
    mesh = scene.geometry["Machined steel inlet"]
    cap = mesh.triangles[np.all(np.isclose(mesh.triangles[:, :, 0], -.012), axis=1), :, 1:]
    def hits(yz):
        edge = np.roll(cap, -1, axis=1) - cap
        diff = yz - cap
        sign = edge[:, :, 0]*diff[:, :, 1] - edge[:, :, 1]*diff[:, :, 0]
        return np.any(np.all(sign >= -1e-13, axis=1) | np.all(sign <= 1e-13, axis=1))
    assert not hits(np.zeros(2))
    for theta in np.arange(8) * np.pi / 4:
        radial = np.array([np.cos(theta), np.sin(theta)])
        assert not hits(radial * .034)
        assert hits(radial * .039)
