from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_edges as model


def test_tied_edge_and_interior_peaks():
    x = np.arange(-4, 5)
    y = (abs(x) == 4).astype(float)
    result = model.peaks(x, y, 0)
    assert result["wide_x_mm"] == [-4, 4]
    assert result["edge_advantage_mm"] == result["gain_mm"] == 1
    y[4] = 1
    assert model.peaks(x, y, 0)["edge_advantage_mm"] == 0
    with pytest.raises(ValueError):
        model.peaks(x, y, 12)


def test_introduced_deviations_persist_without_boundary():
    root = model.prior.prior.ROOT
    raw = (root / "workcell-roller-footprint-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-edges-v1.json").read_text())
    assert sha256(raw).hexdigest() == doc["parent_sha256"] == model.PARENT
    assert sum(c["total"] for c in doc["counts"].values()) == 207
    assert doc["counts"]["both"] == dict(total=30, introduced=10)
    parent = json.loads(raw)
    expected = {(r["roller"], c) for r in parent["cases"]
                for j,c in enumerate(parent["centers_mm"])
                if abs(r["fine_shifts_mm"][-2][j]) <= .1 < abs(r["fine_shifts_mm"][-1][j])}
    assert {(r["roller"], r["center_mm"]) for r in doc["cases"]} == expected
    for r in doc["cases"]:
        a, b = r["source"], r["export"]
        assert a["wide_x_mm"] == b["wide_x_mm"] == [0]
        assert r["wide_mm"] == pytest.approx(r["narrow_mm"]+b["gain_mm"]-a["gain_mm"])
        assert r["without_edges_mm"] < -.1
