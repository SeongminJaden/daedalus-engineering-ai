import numpy as np
import pytest
from PIL import Image

from scripts.prepare_app_stress_surface import make_surface
from scripts.surface_filter_388 import bilinear, encode, factor, linear, score, textured_surface, uv_probes


def test_colour_roundtrip_and_repeat():
    codes = np.arange(256)
    np.testing.assert_allclose(255 * encode(linear(codes)), codes, atol=1e-10)
    grid = np.arange(4).reshape(2, 2, 1)
    points = np.array([[.25, .75], [.75, .25], [0, 0], [.5, .5], [1, 1]])
    np.testing.assert_allclose(bilinear(grid, points).ravel(), [0, 3, 1.5, 1.5, 1.5])


def test_material_factor_and_corrupted_ramp():
    model = make_surface(128, 512)
    blob = model.export(file_type="glb")
    mesh, rgb = textured_surface(blob)
    sites = np.asarray(list(uv_probes(mesh)))
    assert factor(blob) == pytest.approx([.4, .4])
    assert score(linear(rgb[:, :, :2]), sites, factor(blob))["within_10mm"] == 289
    damaged = np.array(model.visual.material.image)
    damaged[:, :, 0] = 0
    model.visual.material.image = Image.fromarray(damaged)
    _, rgb = textured_surface(model.export(file_type="glb"))
    assert score(linear(rgb[:, :, :2]), sites, factor(blob))["within_10mm"] == 0


def test_candidate_identity_preserves_source_codes(monkeypatch, tmp_path):
    import hashlib
    import json
    from scripts import surface_filter_388 as study

    blob = make_surface(32, 64).export(file_type="glb")
    ref = tmp_path / "archive.json"
    ref.write_text(json.dumps({"source": {"sha256": hashlib.sha256(blob).hexdigest()},
                               "returned": {"sha256": "unmatched"}}))
    monkeypatch.setattr(study, "ARCHIVE", ref)
    with pytest.raises(ValueError, match="returned"):
        study.compare(blob, blob)
    result = study.compare(blob, blob, candidate=True)
    assert not result["matches_web_388"]
    assert result["source"] == result["local_box"] == result["returned"]
