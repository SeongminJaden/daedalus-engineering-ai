import copy
import json
import pytest
from projects.manipulator import embodiment_focus_ladder_wall_decision as study


def test_exact_regeneration_without_motion(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Use pinned observations only")
    monkeypatch.setattr(study.thick,"audit",forbidden)
    monkeypatch.setattr(study.thick.ladder,"audit",forbidden)
    assert study.encoded(study.export()).encode()==study.ARCHIVE.read_bytes()


def test_common_seed_distinct_release_and_budget_margins():
    data=json.loads(study.ARCHIVE.read_bytes())
    episodes=data["episodes"]
    assert len({e["design_sha256"] for e in episodes.values()})==2
    assert len({e["release_sha256"] for e in episodes.values()})==2
    for e in episodes.values():
        assert e["movement"]["start_sha256"]==data["folded_seed_sha256"]
        assert e["movement"]["terminal_sha256"]==e["hold"]["start_sha256"]
        assert e["hold"]["terminal_sha256"]==e["marks"][0]["start_sha256"]
        assert e["marks"][0]["terminal_sha256"]==e["marks"][1]["start_sha256"]
    d=data["decisions"]
    assert d["registered"]["pareto"]==["3.5","3.6"]
    assert d["registered"]["lightest_choice"]=="3.5" and d["lower_stress"]["lightest_choice"] is None
    s=d["ten_percent_stress_reserve"]
    assert s["pareto"]==["3.6"]
    assert s["scores"]["3.5"]["mark_margins"][1]["stress_pa"]==pytest.approx(-14.88329906245)


def test_missing_or_failed_mark_and_invalid_limit():
    data=json.loads(study.ARCHIVE.read_bytes())
    e=copy.deepcopy(data["episodes"]["3.6"])
    b=data["decisions"]["registered"]["budgets"]
    e["marks"][0]["stress_pa"]=None
    assert study.assess(e,b)["status"]=="unassessed"
    e["marks"][0]["status"]="blocked"
    r=study.decide({"3.6":e},b)
    assert r["lightest_choice"] is None and r["scores"]["3.6"]["status"]=="ineligible"
    assert r["scores"]["3.6"]["mark_margins"][0]["stress_pa"] is None
    with pytest.raises(ValueError):
        study.assess(e,dict(b,stress_pa=float("inf")))
