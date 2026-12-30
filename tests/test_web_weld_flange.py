import io

import numpy as np
import pytest
import trimesh

from scripts.web_weld_flange import build


@pytest.fixture(scope="module")
def scene():
    raw = build()
    assert raw == build()
    return trimesh.load_scene(io.BytesIO(raw), file_type="glb", process=False)


def test_pierced_sheet_and_rib(scene):
    mesh = scene.to_mesh()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    assert mesh.is_volume and mesh.euler_number == -2
    np.testing.assert_allclose(mesh.extents * 1000, [256, 128, 5.5], atol=1e-5)
    # A vertical translation preserves projected area times sheet gauge.
    area = 256 * 128 - 2 * 48 * 6**2 * np.sin(np.pi / 48)
    assert mesh.volume * 1e9 == pytest.approx(area * 1.5, abs=.01)
    top = scene.geometry["paint"]
    assert (top.face_normals[:, 2] > 0).all()
    for x in (-88, 88):
        distance = np.linalg.norm(top.vertices[:, :2]*1000 - [x, 14], axis=1)
        rim = top.vertices[distance < 6.01] * 1000
        assert len(rim) == 96
        np.testing.assert_allclose(rim.mean(0), [x, 14, 0], atol=1e-5)
        np.testing.assert_allclose(distance[distance < 6.01], 6, atol=1e-5)


def test_six_weld_pairs(scene):
    paint = scene.geometry["paint"]
    np.testing.assert_allclose(paint.visual.uv, paint.vertices[:, :2]/[.256,.128]+.5, atol=1e-6)
    normals = np.asarray(paint.visual.material.normalTexture).astype(float)/127.5 - 1
    assert normals.shape == (512, 1024, 3)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    pairs = np.arange(112, 913, 160)[:, None] + [-7, 6]
    for row, light, target in [(96, [0, 0, 1], 0), (96, [.96, 0, .28], .309502),
                               (32, [.96, 0, .28], 0)]:
        values = normals[row, pairs] @ light
        np.testing.assert_allclose(values[:, 0] - values[:, 1], target, atol=1e-6)


def test_compact_back_preserves_rendered_corners(scene):
    compact = trimesh.load_scene(io.BytesIO(build(compact_back=True)), file_type="glb", process=False)
    for name in ("paint", "back"):
        old, new = scene.geometry[name], compact.geometry[name]
        assert len(np.unique(new.faces)) == len(new.vertices)
        np.testing.assert_array_equal(old.triangles, new.triangles)
        np.testing.assert_allclose(old.vertex_normals[old.faces], new.vertex_normals[new.faces], atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(new.vertex_normals, axis=1), 1, atol=1e-6)
    assert len(compact.geometry["back"].vertices) == 1111
    np.testing.assert_array_equal(scene.geometry["paint"].visual.uv, compact.geometry["paint"].visual.uv)
