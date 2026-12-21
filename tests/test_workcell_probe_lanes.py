import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_lanes import PARENT, archive, summarize


def test_reverse_and_singleton_runs():
    summary = summarize(np.arange(9,3,-1),np.array([0,-1,1,-2,1,0]))
    assert summary["runs_x_mm"] == [[9,8],[6,6],[4,4]]
    assert summary["min_x_mm"] == 6 and summary["contacts"] == 4


def test_all_lanes_and_prior_contact_indices():
    report = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-lanes.json").read_text())
    assert report["parent_sha256"] == PARENT
    prior = archive("workcell-web-400-probe-local.json",PARENT)
    for key,lanes in report["cases"].items():
        assert len(lanes)==8
        for i,r in enumerate(lanes):
            assert r["lane"]==i and r["z_mm"]==103-9*i
            assert [r["first_x_mm"],r["last_x_mm"]]==([1125,25] if i%2 else [25,1125])
            assert r["stations"]==1101 and 25<=r["min_x_mm"]<=1125
            assert (r["min_gap_mm"]<=0)==bool(r["contacts"])
            assert r["contacts"]==sum(abs(a-b)+1 for a,b in r["runs_x_mm"])
            assert r["face_evaluations"]>=2*r["stations"]
            if i!=2:
                assert not r["contacts"]
        hits = prior["cases"][key]["results"]["original"]["hit_indices"]
        assert lanes[2]["runs_x_mm"]==([[510+min(hits),510+max(hits)]] if hits else [])
