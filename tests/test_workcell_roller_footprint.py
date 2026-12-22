from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_footprint as model


def test_nested_footprint_can_introduce_a_shift():
    x = np.arange(-8., 8.25, .25)
    a = np.zeros_like(x)
    b = a.copy()
    b[x == .5] = .2
    rows = model.sweep(a, b, x)
    assert rows[0][4] == 0 and rows[1][4] == .2
    with pytest.raises(ValueError):
        model.sweep(a, b[:-1], x)


def test_paired_widths_and_pitch_sensitivity():
    root = model.prior.ROOT
    raw = (root / "workcell-roller-contact-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-footprint-v1.json").read_text())
    assert sha256(raw).hexdigest() == doc["parent_sha256"] == model.PARENT
    assert doc["centers_mm"] == model.CENTERS and doc["widths_mm"] == model.WIDTHS
    assert [r["roller"] for r in doc["cases"]] == [r["roller"] for r in json.loads(raw)["cases"]]
    a, b = [np.array([r[key] for r in doc["cases"]]) for key in ("shifts_mm","fine_shifts_mm")]
    assert a.shape == b.shape == (23,5,9)
    assert abs(a-b).max() < .005
    np.testing.assert_array_equal(abs(a) > .1, abs(b) > .1)
    assert (a > .1).sum(axis=(0,2)).tolist() == [54,54,48,32,0]
    assert (a < -.1).sum(axis=(0,2)).tolist() == [18,17,17,16,11]
