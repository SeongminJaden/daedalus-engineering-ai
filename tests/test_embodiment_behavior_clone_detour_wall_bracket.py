import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_wall_bracket as model


def test_nonmonotonic_status_transitions_retained():
    r = [{"wall_error_mm":d,"outcome":{"status":s}} for d,s in
         [(0,"released"),(-.025,"budget_exhausted"),(-.050,"released"),(.025,"released")]]
    assert model.brackets(r,-1)==[[0,-.025],[-.025,-.05]]
    assert not model.brackets(r,1)


def test_archived_endpoints_and_grid_coverage():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-wall-bracket-v1.json"
    archive = json.loads(path.read_text())
    parent = model.prior.fit.matrix.load(*model.SOURCE)
    for case,results in archive["cases"].items():
        rows = results["rows"]
        previous = parent["cases"][case]
        assert [r["wall_error_mm"] for r in rows] == sorted([-.1,0,.1,*model.OFFSETS])
        for r in rows:
            assert r["assumed_wall_mm"] == pytest.approx(previous["physical_wall_mm"]+r["wall_error_mm"])
            assert len(r["replay_sha256"]) == 64
            assert r["outcome"]["stopping_tick"] <= 72
        for r in previous["rows"]:
            reused = next(n for n in rows if n["wall_error_mm"] == r["wall_error_mm"])
            assert reused["outcome"] == r["outcome"] and reused["replay_sha256"] == r["replay_sha256"]
        for sign,key in [(-1,"negative_transitions_mm"),(1,"positive_transitions_mm")]:
            assert results[key] == model.brackets(rows,sign)
