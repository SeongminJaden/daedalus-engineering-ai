from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_phase_bound as model


def test_between_grid_witness_and_window_guard():
    a = np.arange(24) * np.pi / 12
    hull = 20 * np.column_stack((np.cos(a), np.sin(a)))
    x = np.array([-8., -4., -1., 0., 1., 4., 8.])
    y = np.interp(x-.4, *model.prior.rotated(hull, 3.123).T) - .08
    result = model.bracket(hull, x, y)
    assert result["lower_mm"] == 0
    assert result["upper_mm"] <= .0001
    assert result["decision"] == "pass"
    with pytest.raises(ValueError, match="coverage"):
        model.bracket(hull, x*3, y)


def test_all_ray_brackets_exclude_threshold():
    root = model.prior.fit.prior.ROOT
    raw = (root / "workcell-roller-phase-fit-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-phase-bound-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    for old, row in zip(json.loads(raw)["cases"], doc["cases"], strict=True):
        assert row["roller"] == old["roller"]
        assert row["suffix_only"] == (row["roller"] == 12)
        assert .1 < row["lower_mm"] <= old["all_ray_refit"]["peak_mm"]
        assert 0 < row["upper_mm"] - row["lower_mm"] < .0002
        assert row["decision"] == "fail"
