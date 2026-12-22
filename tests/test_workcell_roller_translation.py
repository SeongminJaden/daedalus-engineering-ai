from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_translation as model


def test_recovers_interior_optimum_and_clamps_shift():
    profile = np.array([[-5., 0.], [0., 5.], [5., 0.]])
    x = np.array([-2., 0., 2.])
    y = np.interp(x-.37, *profile.T) + .19
    assert model.solve(profile, x, y) == pytest.approx((.37, .19, 0.))
    dx, dy, peak = model.solve(profile, x, y, bound=.2)
    assert (dx, dy, peak) == pytest.approx((.2, .19, .17))
    with pytest.raises(ValueError):
        model.solve(profile, x, y, bound=4.)


def test_paired_holdout_and_joint_bounds():
    root = model.prior.ROOT
    raw = (root / "workcell-roller-shift-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-translation-v1.json").read_text())
    assert sha256(raw).hexdigest() == doc["parent_sha256"] == model.PARENT
    assert set(doc["x_mm"][:9]).isdisjoint(doc["x_mm"][9:])
    assert [r["roller"] for r in doc["cases"]] == [12, 13, 17, 23]
    for r in doc["cases"]:
        residual = abs(np.array(r["residuals_mm"]))
        assert len(residual) == 21
        assert r["training_peak_mm"] == pytest.approx(max(residual[:9]))
        assert r["held_out_peak_mm"] == pytest.approx(max(residual[9:]))
        assert r["training_peak_mm"] < .1 < r["joint_refit_peak_mm"] <= r["held_out_peak_mm"]
