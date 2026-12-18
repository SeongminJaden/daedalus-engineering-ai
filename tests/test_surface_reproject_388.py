from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import surface_reproject_388 as repro
from scripts.prepare_app_stress_surface import make_surface


def test_repair_scrambled_uv_and_keep_geometry(tmp_path, monkeypatch):
    mesh = make_surface(32, 512)
    source = mesh.export(file_type="glb")
    ref = tmp_path / "inputs.json"
    ref.write_text(json.dumps({"source": {"sha256": sha256(source).hexdigest()},
                               "returned": {"sha256": "unmatched"}}))
    monkeypatch.setattr(repro, "ARCHIVE", ref)
    mesh.visual.uv = 1 - mesh.visual.uv
    mesh.vertices[:, 2] += .001
    altered = mesh.export(file_type="glb")
    with pytest.raises(ValueError, match="returned"):
        repro.study(source, altered)
    out = tmp_path / "local.glb"
    result = repro.study(source, altered, allow_candidate=True, save_64=out)
    assert not result["matches_web_388"]
    assert result["height_within_100um"] == 0
    row = next(r for r in result["cases"] if r["size_px"] == [64, 64])
    assert row["checker_correct"] == row["address"]["within_10mm"] == 289
    assert row["checker_and_height"] == 0
    assert row["sha256"] == sha256(out.read_bytes()).hexdigest()
    repaired, texture = repro.textured_surface(out.read_bytes())
    assert texture.shape == (64, 64, 3)
    np.testing.assert_array_equal(repaired.triangles, repro.textured_surface(altered)[0].triangles)
    with pytest.raises(FileExistsError):
        repro.study(source, altered, allow_candidate=True, save_64=out)
