import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_continuous import bracket, PARENT, archive


def test_between_station_contact_in_either_direction():
    tri = np.array([[[.5,13.499,0],[.4,14.,-.2],[.6,14.,.2]]])
    for a,b in ((0,1),(1,0)):
        result = bracket(tri,[a,0,0],[b,0,0],a)
        assert result["lower_mm"] <= -.001+1e-10
        assert result["upper_mm"] < 0
        assert result["witness_x_mm"] == .5 and not result["unresolved"]


def test_depth_limit_retains_uncertain_interval():
    tri = np.array([[[.25,13.499,0],[.2,14.,-.2],[.3,14.,.2]]])
    result = bracket(tri,[0,0,0],[1,0,0],0,max_depth=0)
    assert result["lower_mm"] < 0 < result["upper_mm"]
    assert result["unresolved"][0][:2]==[0,1]


def test_nominal_minima():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-continuous.json").read_text())
    assert data["parent_sha256"] == PARENT
    prior = archive("workcell-web-400-probe-lanes.json",PARENT)
    for key,rows in data["cases"].items():
        assert [r["lane"] for r in rows]==[0,1,3,4,5,6,7]
        for r in rows:
            seed = prior["cases"][key][r["lane"]]
            assert 0 < r["lower_mm"] <= r["upper_mm"] <= seed["min_gap_mm"]+1e-9
            assert r["upper_mm"]-r["lower_mm"]<=.001
            assert not r["unresolved"] and 25<=r["witness_x_mm"]<=1125
