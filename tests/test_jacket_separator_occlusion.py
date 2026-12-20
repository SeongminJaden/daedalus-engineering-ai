import json

import numpy as np
import pytest

from scripts.jacket_separator_occlusion import DATA, evaluate, study, verify_open
from scripts.jacket_separator_polygon import integrate, projected_crops


def test_explicit_square_covers_one_pixel_equivalent():
    ref = json.loads((DATA/"jacket-separator-position-v1.json").read_bytes())
    _,uv,values = next(projected_crops(DATA/"complex-workcell-001.glb",ref["source_sha256"],[(0,0)],.0515))
    verify_open(uv)
    square = np.array([[[0,0],[1,0],[0,1]],[[1,0],[1,1],[0,1]]])+[28.5,22.5]
    blocked = np.concatenate([uv,square])
    with pytest.raises(ValueError):
        verify_open(blocked)
    test = np.ones((16,16),bool)
    test[::4,::4] = False
    assert integrate(blocked)[test] == pytest.approx(values-1,abs=1e-8)


def test_strict_limit_and_unknown_obstruction():
    a,b = np.array([10.]),np.array([8.])
    assert evaluate(a,b,9,1)["frozen_separates"]
    assert not evaluate(a,b,9,2)["robust_limit_exists"]
    with pytest.raises(ValueError):
        evaluate(a,b,9,37)


def test_local_and_archived_decisions():
    local = study(DATA/"jacket-separator-001.glb")
    for view in local["views"]:
        for row in view["results"]:
            assert row["source_alerts"] == row["candidate_alerts"]
    ref = json.loads((DATA/"jacket-separator-occlusion-v1.json").read_bytes())
    first,second = ref["views"]
    rows = {r["budget_px2"]:r for r in first["results"]}
    assert rows[1]["source_alerts"] == 524
    assert rows[32]["robust_limit_exists"] and not rows[33]["robust_limit_exists"]
    assert not any(r["robust_limit_exists"] for r in second["results"])
