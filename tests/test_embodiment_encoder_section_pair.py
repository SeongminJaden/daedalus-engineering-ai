import pytest
from projects.manipulator import embodiment_encoder_section_pair as study


def test_geometry_and_stationary_tradeoff():
    d=study.report()
    rows=d["rows"]
    assert len(rows)==len({r["design_sha256"] for r in rows})==6
    selected,=[r for r in rows if r["stationary_pass"]]
    assert selected["length"]=="short" and tuple(selected["section_mm"])==(40,90,3.5)
    assert selected["design_sha256"]==d["selected_static"]
    assert selected["target"]["load"]["torque_nm"]==pytest.approx(3.6949923)
    for r in rows:
        assert r["dynamic_outcome"] is None
        for ep in (r["start"],r["target"]):
            assert len(ep["stock_pairs"])==10
        assert r["stationary_pass"]==(r["start"]["eligible"] and r["target"]["eligible"])
    thick,=[r for r in rows if r["length"]=="short" and tuple(r["section_mm"])==(40,80,4.)]
    assert thick["target"]["checks"]["stress"] and not thick["target"]["checks"]["holding"] and not thick["target"]["checks"]["mass"]


def test_no_selection_when_all_failed():
    assert study.select([dict(stationary_pass=False)]) is None
