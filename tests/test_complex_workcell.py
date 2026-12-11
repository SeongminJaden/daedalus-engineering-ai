"""Readback checks for the synthetic conveyor scene, using a local tag fixture."""
import hashlib
import json

import numpy as np
from PIL import Image
import pytest
import trimesh

from scripts.prepare_complex_workcell import build


def plate(path, mirror=False):
    # AprilTag 36h11 ID 17 in the canonical orientation, with a white margin.
    rows = ["1111111111", "1000000001", "1000110001", "1010001101", "1001101101",
            "1001110101", "1011000001", "1001011001", "1000000001", "1111111111"]
    cells = np.array([list(row) for row in rows], dtype=np.uint8)
    image = Image.fromarray(np.kron(cells, np.full((16, 16), 255, dtype=np.uint8)))
    uv = np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
    surface = trimesh.Trimesh(np.column_stack((uv * .1, np.zeros(4))),
                              [[0, 1, 2], [0, 2, 3]], process=False)
    if mirror:
        uv[:, 0] = 1 - uv[:, 0]
    material = trimesh.visual.material.PBRMaterial(baseColorTexture=image.convert("RGB"),
                                                 doubleSided=True)
    surface.visual = trimesh.visual.texture.TextureVisuals(uv=uv, material=material)
    surface.export(path)


def test_workcell_round_trip(tmp_path):
    tag = tmp_path / "tag.glb"
    plate(tag)
    output = tmp_path / "first"
    record = build(tag, output)
    assert record == build(tag, tmp_path / "second")
    assert record == json.loads((output / "manifest.json").read_text())
    glb = output / record["file"]
    assert record["sha256"] == hashlib.sha256(glb.read_bytes()).hexdigest()
    scene = trimesh.load_scene(glb, process=False)
    assert len(scene.geometry) == record["nodes"] == 147
    assert 100_000 <= record["triangles"] <= 300_000
    assert all(mesh.is_volume for key, mesh in scene.geometry.items() if key != "tag17")
    assert np.allclose(scene.geometry["tag17"].face_normals, [0, 1, 0])
    anchors = record["anchors"]
    assert np.allclose(anchors["tag17"]["bounds_centers_m"], [[1.10, .7501, -.62]])
    assert anchors["bushing"]["count"] == 36
    for family, count, gap in (("roller", 24, .01), ("bin", 4, .03), ("cable", 8, .003)):
        assert anchors[family]["count"] == count
        assert anchors[family]["minimum_gap_m"] == pytest.approx(gap, abs=1e-7)

    # Touching supports are intentional. All other bounds are spatially separated.
    bounds = np.array([mesh.bounds for mesh in scene.dump()])
    upper = np.minimum(bounds[:, None, 1], bounds[None, :, 1])
    lower = np.maximum(bounds[:, None, 0], bounds[None, :, 0])
    assert not np.triu(np.all(upper - lower > 1e-6, axis=2), k=1).any()


def test_mirrored_tag_fails_before_export(tmp_path):
    tag = tmp_path / "mirrored.glb"
    plate(tag, mirror=True)
    with pytest.raises(ValueError, match="UV coordinates"):
        build(tag, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()
