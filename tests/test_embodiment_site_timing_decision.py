import json
import pytest
from projects.manipulator import embodiment_site_timing_decision as study


def test_exact_report_and_decisions():
    r=study.report()
    assert json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n"==study.ARCHIVE.read_text()
    cases=r["scenarios"]
    assert cases["original_deadline"]["eligible"]==[]
    assert cases["relaxed_deadline"]["eligible"]==["fold_3s"]
    assert cases["relaxed_deadline_tighter_effort"]["eligible"]==[]
    slow=r["evidence"]["candidates"][2]
    assert slow["goal_error_at_2s_m"]>.06 and slow["values"]["goal_error_m"]<.001
    assert cases["original_deadline"]["outcomes"][2]["failed"]==["completion_s"]
    assert cases["relaxed_deadline_tighter_effort"]["outcomes"][2]["failed"]==["squared_torque_nm2_s"]


def test_effort_identity_bounds_and_missing_evidence():
    e=study.observed()
    f=json.loads((study.ROOT/list(study.PINS)[1]).read_bytes())
    for i,source in [(1,f["control"]),(2,f)]:
        assert e["candidates"][i]["values"]["squared_torque_nm2_s"]==pytest.approx(source["effort"]["total_squared_applied_nm2_s"],abs=1e-12)
    budgets=e["candidates"][2]["values"].copy()
    assert study.decide(e,budgets)["eligible"]==["fold_3s"]
    budgets["stress_pa"]=None
    result=study.decide(e,budgets)
    assert result["outcomes"][2]["status"]=="unassessed" and not result["eligible"]
    e["candidates"][2]["values"]["goal_error_m"]=None
    assert "goal_error_m" in study.decide(e,study.LIMITS)["outcomes"][2]["unassessed"]
    with pytest.raises(ValueError,match="Invalid budget"):
        study.decide(e,dict(study.LIMITS,clipped_updates=.5))


def test_tampered_archive(tmp_path):
    for f in study.PINS:
        (tmp_path/f).write_bytes((study.ROOT/f).read_bytes())
    with (tmp_path/next(iter(study.PINS))).open("ab") as file:
        file.write(b" ")
    with pytest.raises(ValueError,match="digest mismatch"):
        study.observed(tmp_path)
