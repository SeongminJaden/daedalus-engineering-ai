import json
import pytest
from projects.manipulator import embodiment_gasket_decision_dataset as data


def test_round_trip_without_rollout_or_reselection(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Must consume only frozen evidence")
    monkeypatch.setattr(data.experiment,"audit",forbidden)
    monkeypatch.setattr(data.experiment.selection,"choose",forbidden)
    result=data.export()
    assert data.historical.encoded(result).encode()==data.ARCHIVE.read_bytes()
    check=data.validate(result)
    assert check["episodes"]==2 and check["decisions"]==5
    assert check["coverage"]["passed"]==check["unique_executions"]==6


def test_task_groups_shared_starts_margins_and_null_choice():
    d=json.loads(data.ARCHIVE.read_bytes())
    assert len(d["commissioning_groups"])==2
    for k,e in d["episodes"].items():
        group=d["commissioning_groups"][e["inputs"]["commissioning_group"]]
        assert e["marks"][0]["start_state_sha256"]==group["release_sha256"]
        assert len(group["development_episode_ids"])==2
        for a,b in zip(e["marks"],e["marks"][1:]):
            assert a["final_sample_state_sha256"]==b["start_state_sha256"]
        assert e["inputs"]["task_group"]==d["task_group"]
        record=d["decisions"]["lower_torque"]["options"][k]
        expected=[3.5-m["requested_torque_nm"] for m in e["marks"]]
        assert [m["requested_torque_nm"] for m in record["mark_margins"]]==pytest.approx(expected)
    assert d["decisions"]["twenty_percent_torque_reserve"]["selected_score"] is None
    assert d["decisions"]["twenty_percent_torque_reserve"]["selected_evaluation_episode_id"] is None


def test_censored_coverage_and_tamper_refusal():
    marks=[dict(status=s,trace_sha256=t) for s,t in (("failed","trace"),("abstained",None),("blocked",None))]
    assert data.coverage(marks)==dict(required=3,executed=1,passed=0,failed=1,abstained=1,blocked=1,ik_failed=0)
    assert data.margin(4.,None) is None
    d=json.loads(data.ARCHIVE.read_bytes())
    d["decisions"]["lower_torque"]["selected_score"]["status"]="eligible"
    with pytest.raises(ValueError):
        data.validate(d)
