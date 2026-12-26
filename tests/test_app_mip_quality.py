import numpy as np
from PIL import Image
import pytest

from scripts.screen_app_mip_quality import measure, audit


def test_detail_loss_at_coarse_level():
    pixels = np.indices((16,16)).sum(axis=0) % 2 * 255
    image = Image.fromarray(pixels.astype("uint8")).convert("RGB")
    assert measure(image, 0, 16)["mean_absolute_rgb_error"] == 0
    assert measure(image, 3, 16)["mean_absolute_rgb_error"] > 100
    with pytest.raises(ValueError):
        measure(image, 5, 16)


def test_pinned_texture_control():
    rows = audit()["rows"]
    assert rows[0]["mean_absolute_rgb_error"] == 0
    assert rows[-1]["modeled_texture_bytes"] < rows[0]["modeled_texture_bytes"]
    assert rows[-1]["mean_absolute_rgb_error"] > rows[0]["mean_absolute_rgb_error"]
