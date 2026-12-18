import json

import numpy as np
from PIL import Image
import pytest

from scripts.paired_surface_388 import ROOT
from scripts.prepare_app_stress_surface import make_surface
from scripts.surface_coordinates_388 import calibration, metrics, sample


def test_known_ramp_and_mirrored_channel():
    mesh = make_surface(128, 512)
    source = sample(mesh.export(file_type="glb"))
    record = json.loads((ROOT / "surface-coordinates-388-v1.json").read_bytes())
    assert metrics(source) == record["source"]
    assert metrics(source)["within_10mm"] == 289
    image = np.array(mesh.visual.material.image)
    image[:, :, 0] = 255 - image[:, :, 0]
    mesh.visual.material.image = Image.fromarray(image)
    mirrored = sample(mesh.export(file_type="glb"))
    np.testing.assert_array_equal(source[:, :3], mirrored[:, :3])
    assert metrics(mirrored)["rms_mm"] > 500
    result = calibration(mirrored)
    assert result["test"] == 136 and result["affine"]["within_10mm"] == 136


def test_constant_channel_and_held_out_corruption():
    rows = np.zeros((289, 5))
    rows[:, :2] = np.indices((17, 17)).reshape(2, -1).T / 17
    assert calibration(rows)["affine"] is None
    rows[:, 3:] = rows[:, :2]
    rows[17:34, 3] += .01
    assert calibration(rows)["affine"]["rms_mm"] == pytest.approx(10 / np.sqrt(8))
