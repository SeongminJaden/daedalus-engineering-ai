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
