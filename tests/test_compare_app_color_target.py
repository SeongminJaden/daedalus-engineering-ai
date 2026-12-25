import io

import numpy as np
import pytest
import trimesh
from PIL import Image

from scripts.compare_app_color_target import compare, source_bytes


def edited(mode):
    scene = trimesh.load_scene(io.BytesIO(source_bytes()), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    if mode == "flip":
        material = mesh.visual.material
        material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif mode == "missing":
        mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh)
    elif mode == "shift":
        scene.apply_translation([0, 0, .01])
    return scene.export(file_type="glb")


def test_identity_and_mirrored_texture():
    good = compare(source_bytes(), 0)
    assert good["status"] == "within_screen" and good["max_channel_error"] == 0
    bad = compare(edited("flip"), 2)
    assert bad["status"] == "outside_screen" and bad["max_channel_error"] > 100


def test_missing_and_unregistered_surface_are_unknown():
    for mode in ("missing", "shift"):
        result = compare(edited(mode), 2)
        assert result["status"] == "review_incomplete"
        assert result["paired_probes"] == 0 and result["max_channel_error"] is None


@pytest.mark.parametrize("tolerance", [-1, 256, float("nan"), True])
def test_invalid_tolerance(tolerance):
    with pytest.raises(ValueError):
        compare(source_bytes(), tolerance)
