import numpy as np
import pytest
from PIL import Image

from scripts.audit_app_texture_minification import measure


def test_flat_and_checkerboard_controls():
    flat = Image.fromarray(np.full((8, 8, 3), 80, dtype=np.uint8))
    result = measure(flat, factor=2, phases=(0,1))
    assert result["max_phase_range_rgb"] == 0
    assert all(p["mean_absolute_rgb_error"] == 0 for p in result["phases"])
    grid = (np.indices((8,8)).sum(axis=0) % 2 * 255).astype(np.uint8)
    result = measure(Image.fromarray(grid), factor=2, phases=(0,1))
    assert result["mean_phase_range_rgb"] == 255
    assert all(p["mean_absolute_rgb_error"] == 127.5 for p in result["phases"])


def test_invalid_sampling():
    image = Image.new("RGB", (7,8))
    with pytest.raises(ValueError):
        measure(image, factor=2, phases=(0,1))
    with pytest.raises(ValueError):
        measure(Image.new("RGB",(8,8)), factor=2, phases=(0,2))


def test_pinned_source_report():
    import json
    from pathlib import Path
    from scripts.audit_app_texture_minification import audit

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-texture-minification-v1.json"
    assert json.loads(path.read_text()) == audit()


def test_return_area_and_edge_controls():
    from scripts.audit_app_texture_minification import compare_images, area_image

    grid = np.zeros((16, 16, 3), dtype=np.uint8)
    grid[:, 8:] = 255
    source = Image.fromarray(grid)
    same = compare_images(source, source, size=4, tolerance=0)
    flipped = compare_images(source, Image.fromarray(grid[:, ::-1].copy()), size=4, tolerance=0)
    assert same["mean_absolute_rgb_error"] == same["mean_signed_edge_error"] == 0
    assert flipped["pixels_above_tolerance"] == 16
    assert flipped["mean_signed_edge_error"] > 0
    with pytest.raises(ValueError):
        area_image(Image.new("RGB",(15,16)), 4)


def test_pinned_return_packet():
    from scripts.audit_app_stress_texture import reference
    from scripts.build_app_return_evidence import packet

    source = reference("surface-128-4096.glb")
    reduced = reference("surface-128-512.glb")
    same = packet("stress-texture", source, 2)
    other = packet("stress-texture", reduced, 2)
    assert same["measurement"]["mean_absolute_rgb_error"] == 0
    assert other["measurement"]["mean_absolute_rgb_error"] > 0
    assert same["credit_debit"] is None
