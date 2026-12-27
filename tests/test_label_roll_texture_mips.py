import numpy as np
import pytest

from scripts import screen_label_roll_texture_mips as study
from scripts.review_label_roll_texture_motion import sample
from scripts.screen_label_roll_texture_visibility import probe_coordinates
from scripts.prepare_label_roll_texture_motion import build


def test_mip_identity_and_residency():
    _, uv, image = probe_coordinates(build())
    rgb, full = study.mip_samples(image, uv, 0)
    reduced, smaller = study.mip_samples(image, uv, 3)
    assert np.array_equal(rgb, sample(uv, image))
    assert smaller < full and np.any(reduced != rgb)
    with pytest.raises(ValueError):
        study.mip_samples(image, uv, -1)


def test_visibility_bound_contrast_screen():
    result = study.audit()
    assert result["rows"][0]["mean_rgb_error"] == 0
    assert all(not frame["attenuated_probe_ids"] for view in result["rows"][0]["views"].values()
               for frame in view)
    assert all(a["spool_rgba8_mip_bytes"] > b["spool_rgba8_mip_bytes"]
               for a, b in zip(result["rows"], result["rows"][1:]))


def test_reject_changed_visibility(monkeypatch, tmp_path):
    path = tmp_path / "changed.json"
    path.write_text("{}")
    monkeypatch.setattr(study, "VISIBILITY", path)
    with pytest.raises(ValueError, match="Changed source or visibility"):
        study.audit()
