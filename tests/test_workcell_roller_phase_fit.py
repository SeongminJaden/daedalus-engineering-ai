from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_phase_fit as model


def test_rotated_source_control():
    angles = np.arange(24) * np.pi / 12
    hull = 20 * np.column_stack((np.cos(angles), np.sin(angles)))
    x = np.array([-8., -4., -1., 0., 1., 4., 8.])
    y = np.interp(x-.4, *model.rotated(hull, 3.).T) - .08
    result = model.optimize(hull, x, y)
    assert result["peak_mm"] < 1e-10
    assert result["angle_deg"] == 3.
    assert result["dx_mm"] == pytest.approx(.4)
    assert result["dy_mm"] == pytest.approx(-.08)


def test_grid_contains_translation_control_and_keeps_holdout_separate():
    root = model.fit.prior.ROOT
    raw = (root / "workcell-roller-translation-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-phase-fit-v1.json").read_text())
    assert sha256(raw).hexdigest() == doc["parent_sha256"] == model.PARENT
    for old, row in zip(json.loads(raw)["cases"], doc["cases"], strict=True):
        assert row["roller"] == old["roller"]
        errors = abs(np.array(row["residuals_mm"]))
        assert row["central"]["peak_mm"] == pytest.approx(max(errors[:9]))
        assert row["held_peak_mm"] == pytest.approx(max(errors[9:]))
        assert row["central"]["peak_mm"] <= old["training_peak_mm"] < .1 < row["held_peak_mm"]
        assert .1 < row["all_ray_refit"]["peak_mm"] <= old["joint_refit_peak_mm"]
