import pytest
from projects.manipulator import embodiment_ak70_label_arbor_lengths as study


def test_release_rejects_original_arm_state_substitution():
    candidate, original = map(study.io.pinned,(study.SHORT,study.short.control.SOURCE))
    assert study.release(candidate)!=study.release(original)
    candidate["release"] = original["release"]
    with pytest.raises(ValueError,match="release"):
        study.release(candidate)


def test_excluded_task_never_queries_policy_or_plant(monkeypatch):
    guard=study.loaded.cube.pan.fixture.prior.s
    monkeypatch.setattr(guard,"admission",lambda *a:dict(admitted=True,historical_goal_gap_m=.019))
    monkeypatch.setattr(study.loaded.cube.adapter,"predict",lambda *a:pytest.fail("queried policy"))
    r=study.report()
    assert r["plan"]["fixed_design"]=="shorter" and len(set(r["plan"]["releases"].values()))==2
    for row in r["cases"].values():
        assert row["status"]=="excluded" and row["run"] is row["command_m"] is None
