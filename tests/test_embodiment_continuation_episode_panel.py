from collections import Counter
import pytest
from projects.manipulator import embodiment_continuation_episode_panel as study


def test_panel_comparison_and_censoring():
    d=study.report()
    rows=d["panel"]["rows"]
    assert len({r["id"] for r in rows})==12 and len({r["group"] for r in rows})==1
    assert Counter(r["status"] for r in rows)==dict(executed=4,geometry_excluded=1,unobserved=7)
    assert all(r["metrics"] is None and r["passed"] is None for r in rows if r["status"]!="executed")
    for decision,ticks,status in zip(d["decisions"],(72,80),("geometry_excluded","unobserved"),strict=True):
        chosen,=(r for r in rows if r["id"]==decision["receipt"]["selected"])
        assert (chosen["wall_mm"],chosen["ticks"],decision["prospective_status"])==("3.61",ticks,status)


def test_no_leakage_and_empty_feasible_set():
    rows=study.export()["rows"]
    with pytest.raises(ValueError,match="development"):
        study.select(rows,"route_s")
    dev=[r for r in rows if r["use"]=="development"]
    assert study.select(dev,"route_s",deadline_s=6.)["selected"] is None
