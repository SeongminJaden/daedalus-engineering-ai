import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_separation import closest, study


def test_diagonal_gap_and_overlapping_regions():
    axes = np.vstack([np.eye(2), -np.eye(2)])
    pin = axes, np.ones(4)
    jaw = axes, np.array([6., 7., -4., -5.])
    j, p, lo, hi = closest(jaw, pin, np.array([4., 5., 1., 1.]))
    assert j == pytest.approx([4., 5.])
    assert p == pytest.approx([1., 1.])
    assert [lo, hi] == pytest.approx([5., 5.])
    with pytest.raises(ValueError):
        closest(pin, pin, np.zeros(4))


def test_workcell_pair_witnesses():
    data = study()
    saved = json.loads((ROOT/"workcell-web-400-jaw-separation.json").read_bytes())
    assert data["parent_sha256"] == saved["parent_sha256"]
    assert len({r["name"] for r in data["rows"]}) == 13
    for r, old in zip(data["rows"], saved["rows"], strict=True):
        assert r["name"] == old["name"]
        assert r["midpoint_error_mm"] <= .1+1e-10
        assert r["gap_um"] >= 1-1e-7
        distance = np.linalg.norm(np.subtract(r["jaw_xz_mm"], r["pin_xz_mm"]))*1000
        assert 0 < r["lower_um"] <= distance <= r["upper_um"]
        assert r["upper_um"]-r["lower_um"] < .000013
        assert distance == pytest.approx(old["upper_um"], abs=.00002)
