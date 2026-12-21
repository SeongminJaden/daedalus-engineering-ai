import json

import numpy as np
import pytest

from scripts.workcell_independent_origins import PARENT, read, screen, study
from scripts.workcell_jaw_center import ROOT


def test_endpoint_and_travel_limits():
    jaws = [np.array([[52., 0.]]), np.array([[87., 0.]])]
    pins = [np.array([[x, 0.]]) for x in (0., -1.)]
    gaps = [np.array([15.])]*2
    result = screen(np.zeros(4), jaws, pins, gaps)
    assert result["passed"] == 1
    assert result["no_jaw"] == [1] and result["travel_limit"] == {"0": [1]}
    with pytest.raises(ValueError, match="pin coverage"):
        screen(np.zeros(4), jaws, pins, [np.array([14.99]), gaps[1]])


def test_diagonal_matches_frozen_holdout():
    d = study()
    assert d == json.loads((ROOT/"workcell-web-400-independent-origins.json").read_bytes())
    prior = json.loads(read("workcell-web-400-overlay-holdout.json", PARENT))
    assert len(d["sites"]) == 36
    assert sum(r["export"]["passed"] for r in d["sites"].values()) == 13839
    for name, row in d["sites"].items():
        assert ("replacement" in row) == (name in prior["selected"])
        assert row.get("replacement", row["export"])["passed"] == 625
        export = row["export"]
        travel = [int(i) for i, ids in export["travel_limit"].items() if int(i) in ids]
        original = prior["failures"]["export"].get(name, {})
        assert travel == original.get("travel_limit", [])
        assert export["no_jaw"] == original.get("no_jaw", [])
