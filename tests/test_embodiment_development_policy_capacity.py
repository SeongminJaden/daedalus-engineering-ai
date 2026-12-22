import json
import math
import pytest
from projects.manipulator import embodiment_development_policy_capacity as study


def test_signed_bounds_and_feasible_design_ties():
    assert study.interval(4,2) == (0,3)
    assert study.interval(4,-2) == (0,7)
    assert study.interval(12,-2) == (1,11)
    assert study.interval(-12,2) == (1,11)
    assert study.interval(12,1) is None
    assert study.interval(11,0) is None
    assert study.interval(-10,0) == (0,math.inf)
    with pytest.raises(ValueError):
        study.interval(2,math.nan)
    a = dict(status="bounded",design_sha256="a",forearm_mass_kg=1,minimum_payload_kg=0,capacity_kg=1)
    b = dict(a,design_sha256="b",status="unbounded",capacity_kg=None)
    missing = dict(status="incomplete_or_failed")
    assert study.lightest([a,b,missing],1) == ["a","b"]
    assert study.lightest([a,b],1.01) == ["b"]
    assert study.lightest([a,missing],1.01) == []


def test_reproduction_governing_site_and_policy_breakpoint():
    report = study.study()
    assert report == json.loads((study.budget.bc.ROOT/"embodiment-development-policy-capacity-v1.json").read_text())
    shortest = report["results"][0]["design_sha256"]
    assert report["bounded_mass_capacity_pareto"] == {"teacher":[shortest],"clone":[shortest]}
    for case in report["results"]:
        assert len(case["holds"]) == 4
        assert case["witnesses"] == [dict(site=3,joint=2,sign=1)]
        assert case["peak_at_boundary_nm"] == pytest.approx(10.,abs=1e-10)
        assert case["peak_over_bound_nm"] > 10
    distinct = [r for r in report["decisions"] if r["on_open_interval"]["teacher"] != r["on_open_interval"]["clone"]]
    row, = distinct
    assert row["on_open_interval"] == {"teacher":[], "clone":[shortest]}
    assert (row["open_until_kg"]-row["boundary_kg"])*1000 == pytest.approx(.0780823,abs=1e-6)
