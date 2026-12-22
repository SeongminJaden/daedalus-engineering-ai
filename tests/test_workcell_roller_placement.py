from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_placement as model


def test_outward_motion_is_mirrored():
    x = np.arange(-9, 9.125, .125)
    y = np.zeros_like(x)
    export = np.where(x == 9, .2, 0.)
    assert model.shifts(x, y, export, 1) == [0.]*16 + [.2]
    assert model.shifts(x, y, export[::-1], -1) == [0.]*16 + [.2]
    with pytest.raises(ValueError):
        model.shifts(x[:-1], y[:-1], export[:-1], 1)


def test_placement_and_refinement_decisions():
    root = model.edges.prior.prior.ROOT
    raw = (root / "workcell-roller-edges-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-placement-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    rows = doc["cases"]
    assert {(r["roller"], r["center_mm"]) for r in rows if r["introduced"]} == {
        (r["roller"], r["center_mm"]) for r in json.loads(raw)["cases"]}
    shifts = np.array([r["shifts_by_pitch_mm"] for r in rows])
    assert shifts.shape == (46,4,17)
    outside = abs(shifts) > .1
    assert np.diff(outside,axis=1).sum(axis=(0,2)).tolist() == [4,0,0]
    assert outside[:,-1,8].sum() == 11
    assert outside[:,-1].any(axis=1).sum() == 28
    assert not outside[:,-1].all(axis=1).any()
