import io

import pytest
import trimesh

from scripts.audit_app_stress_texture import compare, reference


def test_texture_source_and_flipped_control():
    name = "surface-128-512.glb"
    source = reference(name)
    same = compare(name, source, 0)
    assert same["max_rgb_error"] == 0
    assert same["max_uv_error"] == 0
    mesh = trimesh.load_mesh(io.BytesIO(source), file_type="glb", process=False)
    mesh.visual.uv[:, 0] = 1 - mesh.visual.uv[:, 0]
    flipped = compare(name, mesh.export(file_type="glb"), 2)
    assert flipped["probes_above_rgb_tolerance"] > 0
    assert flipped["max_uv_error"] > .5


def test_invalid_reference_and_tolerance():
    with pytest.raises(ValueError, match="Unknown"):
        reference("../other.glb")
    with pytest.raises(ValueError, match="tolerance"):
        compare("surface-128-512.glb", b"", float("nan"))


def test_patch_edges_detect_blur_and_ignore_identical_image():
    import numpy as np
    from PIL import Image, ImageFilter
    from scripts.audit_app_stress_texture import texture_patches

    yy, xx = np.indices((128, 128))
    checker = (((xx // 2 + yy // 2) % 2) * 255).astype("uint8")
    image = Image.fromarray(checker).convert("RGB")
    same = texture_patches(image, image)
    blurred = texture_patches(image, image.filter(ImageFilter.GaussianBlur(2)))
    assert len(same) == 9
    assert all(p["rgb_mae"] == p["signed_edge_mae"] == 0 for p in same)
    assert all(p["signed_edge_mae"] > 0 for p in blurred)
    assert all(p["supplied_edge_strength"] < p["source_edge_strength"] for p in blurred)
