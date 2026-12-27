import pytest
from projects.manipulator import embodiment_continuation_evidence_bounds as study


def test_pruning_does_not_fabricate_observed_failures():
    d=study.report()
    assert d["potentially_decision_changing_dynamics"]==0
    rows=d["candidates"]
    assert [r["ticks"] for r in rows if r["micrometer"]=="eligible"]==[72,80]
    assert all("prefix_stress" in r["necessary_failures"] for r in rows if r["wall_mm"]=="3.59")
    assert sum(r["locator_record"]=="geometry_excluded" for r in rows)==1
    assert all(r["locator_physical_pass"] is None for r in rows)
    assert d["locator_guard"]["distance_m"]==pytest.approx(.0144222051)


def test_changed_bank_breaks_shared_certificate_and_missing_prefix_stays_unknown():
    p=study.panel.fmt.read(study.panel.fmt.ROOT,*study.panel.SOURCES["locator"])["registration"]
    guard=study.shared_goal_guard(p["goal_m"],"different",p)
    assert guard["status"]=="unassessed"
    panel=study.panel.export()["rows"]
    rows=study.assess(panel,{"3.59":None,"3.61":None},guard)
    unseen=next(r for r in rows if (r["wall_mm"],r["ticks"])==("3.59",80))
    assert unseen["micrometer"]==unseen["two_fixture"]=="unknown"
    p["spacing"]["historical_gap_m"]=.5
    with pytest.raises(ValueError,match="distance"):
        study.shared_goal_guard(p["goal_m"],p["history_sha256"],p)
