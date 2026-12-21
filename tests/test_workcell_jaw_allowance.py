import json

import numpy as np
import pytest

from scripts.workcell_jaw_allowance import AXES, TRAVEL, bracket, fixtures, study
from scripts.workcell_jaw_center import ROOT


def test_bisection_requires_verified_crossing():
    def bounds(e):
        return dict(error_um=e, lower_um=75+2*e, upper_um=75+2*e)
    d = bracket(bounds)
    assert d["feasible"]["error_um"] == 2.5
    assert 2.5 < d["excluded"]["error_um"] <= 2.501
    with pytest.raises(ValueError):
        bracket(lambda e: bounds(0))


def test_site_witnesses_and_bounds():
    d = study()
    saved = json.loads((ROOT/"workcell-web-400-jaw-allowance.json").read_bytes())
    assert d["parent_sha256"] == saved["parent_sha256"]
    sites = {r["name"]:r for r in d["rows"]}
    assert len(sites) == 4
    for row in saved["rows"]:
        pair = sites[row["name"]]
        low, high = pair["feasible"], pair["excluded"]
        assert low["error_um"] == row["feasible"]["error_um"]
        assert 0 < high["error_um"]-low["error_um"] <= .001
        assert low["upper_um"] <= TRAVEL < high["lower_um"]
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export" or name not in sites:
            continue
        for witness in (sites[name]["feasible"], sites[name]["excluded"]):
            j, p = np.array(witness["jaw_um"]), np.array(witness["pin_um"])
            e = witness["error_um"]
            assert max(abs(AXES@j-target))+e <= 100+1e-7
            assert min(room-normals@p)-e >= 1-1e-7
            assert witness["lower_um"] <= np.linalg.norm(j-p)+2*e <= witness["upper_um"]
