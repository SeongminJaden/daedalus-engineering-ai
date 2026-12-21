import json

import numpy as np
import pytest

from scripts import workcell_pin_stagger as model


def test_closed_bias_bounds():
    assert model.interval(np.array([[2., 4.]])) == [-3., -3.]
    assert model.interval(np.array([[2., 4.001]])) is None
    with pytest.raises(ValueError):
        model.interval(np.array([[np.nan, 0.]]))


def test_pair_intervals_and_parent_votes(monkeypatch):
    doc = json.loads((model.prior.ROOT / "workcell-pin-stagger-v1.json").read_text())
    parent = json.loads((model.prior.ROOT / "workcell-pin-redundancy-v1.json").read_text())
    heights = np.array(doc["heights_mm"])
    def archived(path, digest, points):
        np.testing.assert_array_equal(points, doc["sites_xz_m"])
        return heights[0 if path.name == "workcell.glb" else 2]
    monkeypatch.setattr(model.prior.fault.tilt.vertical, "reference", archived)
    assert model.study(model.prior.ROOT) == doc
    clean, *harmful = doc["cases"]
    assert clean["staggered"] == [[-1., 1.]] * 3
    assert len(harmful) == 8
    assert sum(any(row["straight"]) for row in harmful) == 4
    for row in harmful:
        assert row["failed_layouts"] > 0
        assert row["staggered"] == [None] * 3
        control = parent["cases"][row["parent_index"]]
        for bias, key in ((-5, "minus5"), (5, "plus5")):
            assert any(pair and pair[0] <= bias <= pair[1] for pair in row["straight"]) == control[key]
