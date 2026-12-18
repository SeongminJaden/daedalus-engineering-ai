from io import BytesIO

import numpy as np
import pytest
import trimesh

from scripts.workcell_leg_caps import control
from scripts.workcell_leg_scan import inspect_scene, scan, separate


def test_renamed_nodes_and_opposite_local_transforms():
    original = trimesh.load_scene(BytesIO(control(True)), file_type="glb", process=False)
    scene = trimesh.Scene()
    for i, mesh in enumerate(original.geometry.values()):
        shift = [.12, .31, -.22]
        scene.add_geometry(mesh.copy().apply_translation(-np.array(shift)), node_name=f"part-{i}",
                           transform=trimesh.transformations.translation_matrix(shift))
    rows = inspect_scene(scene)
    assert rows == inspect_scene(original)
    detached = rows.pop("leg-1-1")
    assert detached["base"] == detached["culled_misses"] == 288
    assert all(row["cap"] == row["culled_cap"] == 288 for row in rows.values())


def test_crossing_plane_winding_and_occlusion():
    face = np.array([[0., .4, 0.], [0., .4, 1.], [1., .8, 0.]])
    lower = face.copy()
    lower[:, 1] = .1
    points = np.array([[.25, .1], [.75, .1], [2., 2.]])
    np.testing.assert_allclose(scan(np.array([face, lower]), points), [.5, .1, -np.inf])
    assert np.isneginf(scan(np.array([face[::-1]]), points, cull=True)).all()
    np.testing.assert_allclose(scan(np.array([face]), points, cull=True), [.5, -np.inf, -np.inf])


def test_merged_supports_rejected():
    scene = trimesh.load_scene(BytesIO(control()), file_type="glb", process=False)
    with pytest.raises(ValueError, match="Ambiguous"):
        separate(trimesh.Scene(scene.to_mesh()))
