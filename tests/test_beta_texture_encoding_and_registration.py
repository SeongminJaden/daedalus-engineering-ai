import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from scripts import screen_app_fiducial_registration as registration
from scripts import screen_web_texture_encoding as texture

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_texture_encoding_reproduces_and_abstains_on_small_savings():
    report = texture.audit()
    assert report == json.loads((ROOT / "web-texture-encoding-v1.json").read_text())
    assert report["selected"] is None
    rows = {(r["codec"], r["width"]):r for r in report["rows"]}
    assert rows["png", 256]["passes"]
    assert rows["png", 128]["bytes_saved"] > 0 and not rows["png", 128]["passes"]
    assert rows["jpeg70", 256]["bytes_saved"] < 0
    flat = Image.new("RGB", (256, 128), (100, 100, 100))
    with pytest.raises(ValueError):
        texture.quality(flat, flat)


def test_registration_reproduces_and_abstains_on_aperture_problem():
    report = registration.audit()
    assert report == json.loads((ROOT / "app-fiducial-registration-v1.json").read_text())
    rows = {(r["kind"], r["scale"]):r for r in report["rows"]}
    assert rows["flat", 1]["radial_rmse_source_px"] is None
    assert rows["edge", 1]["radial_rmse_source_px"] is None
    assert rows["corner", 1]["radial_rmse_source_px"] < rows["corner", 4]["radial_rmse_source_px"]
    assert registration.fit("corner", 1, 0) == registration.fit("corner", 1, 0)
    with pytest.raises(ValueError):
        registration.shifted_patch("missing", (0, 0))
