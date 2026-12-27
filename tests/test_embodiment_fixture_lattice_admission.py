import math
from unittest.mock import Mock
import pytest
from projects.manipulator import embodiment_fixture_lattice_admission as study


@pytest.fixture(scope="module")
def inputs():
    return study.geometry_inputs()


def test_no_inference_and_independent_coverage_counts(monkeypatch,inputs):
    starts,hist,train,_=inputs
    guard=Mock(side_effect=AssertionError("Geometry planner attempted policy or dynamics"))
    monkeypatch.setattr(study.relay.socket,"execute",guard)
    monkeypatch.setattr(study.relay.cap.indicator.previous,"infer",guard)
    result=study.evaluate(study.PLAN,starts,hist,train)
    guard.assert_not_called()
    cells=result["cells"]
    assert len({tuple(c["xyz_mm"]) for c in cells})==100
    assert result["total"]==result["admitted"]+result["rejected"]==100
    expected=[]
    for c in cells:
        g=[v/1000 for v in c["xyz_mm"]]
        assert c["historical_goal_gap_m"]==min(math.dist(g,k) for k in hist[0])
        assert c["eligible"]==(not c["failed"])
        if c["eligible"]:
            expected.append((max(math.dist(g,t) for _,t,_,_ in starts),c["xyz_mm"]))
    assert len(expected)==result["admitted"]==35
    assert min(expected)==(result["recommended_worst_travel_m"],result["recommended_xyz_mm"])
    assert result["recommended_xyz_mm"]==[475,220,20]
    assert sum(result["admitted_by_height_mm"].values())==len(expected)


def test_preceding_excluded_goals_and_unreachable_sites_stay_ineligible(inputs):
    starts,hist,train,_=inputs
    stepped=study.io.pinned(study.STEP)["registration"]["body"]
    for c in stepped["candidates"]:
        assert min(math.dist(c["goal_m"],h) for h in hist[0])<1e-12
    for origin,reason in (([455,224,77],"historical_goal"),([2000,2000,2000],"outside_outer_reach")):
        r=study.evaluate(dict(study.PLAN,counts=[1,1,1],origin_mm=origin),starts,hist,train)
        assert r["recommended_xyz_mm"] is None and reason in r["cells"][0]["failed"]
