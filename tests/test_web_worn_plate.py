import io

import numpy as np
import pytest
import trimesh

from scripts.web_worn_plate import build


@pytest.fixture(scope="module")
def mesh():
    blob = build()
    assert blob == build()
    return trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()


def test_stock_and_through_hole(mesh):
    np.testing.assert_allclose(mesh.extents*1000, [128, 3, 64], atol=1e-5)
    assert len(np.unique(mesh.vertices.astype(np.float32), axis=0)) == len(mesh.vertices)
    assert mesh.area_faces.min() > 0
    assert mesh.is_volume and mesh.euler_number == 0
    mid = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, .0015, 0])
    r = np.linalg.norm(mid[:, :, [0, 2]]*1000 - [-48, 16], axis=2)
    assert r.min() > 4.99
    assert np.sum((np.abs(r-5)<1e-4).any(axis=1)) >= 64


def test_marks_and_uv(mesh):
    image = np.asarray(mesh.visual.material.baseColorTexture.convert("RGB"))
    assert image.shape == (320, 640, 3)
    uv_expected = np.column_stack(((mesh.vertices[:, 0]+.064)/.128,
                                    (.032-mesh.vertices[:, 2])/.064))
    np.testing.assert_allclose(mesh.visual.uv, uv_expected, atol=1e-6)
    for col, row, rgb in [(200, 70, [236,164,36]), (130,68,[79,64,49]),
                          (487,214,[233,235,211])]:
        assert image[row,col].tolist() == rgb
        assert image[319-row,col].tolist() != rgb


def test_embedded_surface_classes(mesh):
    packed = np.asarray(mesh.visual.material.metallicRoughnessTexture.convert("RGB"))
    color = np.asarray(mesh.visual.material.baseColorTexture.convert("RGB"))
    assert packed[70, 200].tolist() == [255, 150, 0]
    for rgb, expected in [([103, 68, 45], [255, 225, 18]),
                          ([112, 119, 118], [255, 110, 240])]:
        samples = packed[(color == rgb).all(axis=2)]
        assert len(samples) and (samples == expected).all()
