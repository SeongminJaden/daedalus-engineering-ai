import json

import numpy as np
import pytest
from PIL import Image

from scripts.prepare_app_stress_surface import make_surface
from scripts.paired_surface_388 import ROOT
from scripts.surface_checker_388 import measure, score


def test_local_texture_inversion_at_fixed_height():
    mesh = make_surface(128, 512)
    reference = measure(mesh.export(file_type="glb"))
    assert score(reference, reference)["auc"] == 1
    pixels = np.array(mesh.visual.material.image)
    pixels[:, :, 2] = 255 - pixels[:, :, 2]
    mesh.visual.material.image = Image.fromarray(pixels)
    inverted = score(reference, measure(mesh.export(file_type="glb")))
    assert inverted["auc"] == 0
    assert all(r["height_pass"] == 289 and r["both_pass"] == 0 for r in inverted["gates"])


def test_constant_colour_and_incomplete_inputs():
    src = np.column_stack((np.zeros(289), np.arange(289) % 2 * 255))
    candidate = np.full_like(src, [0, 127])
    result = score(src, candidate)
    assert result["auc"] == .5 and result["true_bright"] == 0
    with pytest.raises(ValueError):
        score(src, candidate[:-1])


def test_height_counts_against_independent_archive():
    heights = json.loads((ROOT / "surface-388-probes-v1.json").read_bytes())
    displacement = np.abs(np.array(heights["returned"]["residual_mm"]) - heights["source"]["residual_mm"])
    report = json.loads((ROOT / "surface-checker-388-v1.json").read_bytes())
    assert report["matches_web_388"]
    assert report["candidate_sha256"] == heights["returned"]["sha256"]
    for gate in report["gates"]:
        assert gate["height_pass"] == sum(displacement <= gate["limit_mm"])
