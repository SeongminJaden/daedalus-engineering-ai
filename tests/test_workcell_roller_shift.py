import json

import numpy as np
import pytest

from scripts import workcell_roller_shift as model


def test_constant_shift_and_axis_order():
    v = np.repeat([-.1, 0., .1], 3)
    result = model.fit(v)
    assert result["feasible_shift_mm"] == [0., 0.]
    assert result["x_span_mm"] == .2 and result["z_span_mm"] == 0.
    assert model.fit(v + 2.)["residual_mm"] == pytest.approx(.1)
    with pytest.raises(ValueError):
        model.fit([np.nan] * 9)


def test_all_extremal_bounds_and_identity_control():
    doc = json.loads((model.ROOT / "workcell-roller-shift-v1.json").read_text())
    assert model.study() == doc
    raw = json.loads((model.ROOT / "workcell-roller-deck-v1.json").read_text())
    for row, src in zip(doc["cases"], raw["cases"], strict=True):
        a, b = np.array(src["roller_mm"]), np.array(src["pin_mm"])
        for name, v in (("body", a), ("pin", b), ("differential", a-b)):
            fit = row[name]
            assert max(abs(v-fit["shift_mm"])) == pytest.approx(fit["residual_mm"])
            assert (fit["feasible_shift_mm"] is None) == (max(v-.1) > min(v+.1))
        assert row["differential"]["feasible_shift_mm"] is None
        assert (row["body"]["feasible_shift_mm"] is not None) == row["suffix_only"]
        assert (row["pin"]["feasible_shift_mm"] is not None) == (row["roller"] == 23)
