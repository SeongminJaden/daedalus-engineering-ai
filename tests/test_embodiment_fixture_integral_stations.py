from copy import deepcopy
import pytest
from projects.manipulator import embodiment_fixture_integral_stations as both


def test_second_station_only_and_original_evidence(monkeypatch):
    data=both.frozen("embodiment-fixture-refit-stations-v1.json",both.CONTROL_SHA256)
    def replay(key,task_id,early_phase,hold_phase,sum_over_time,expected_prehold_sha256):
        assert task_id==both.SECOND and early_phase==hold_phase and sum_over_time
        prior=next(r for r in data["cases"] if (r["role"],r["task_id"],r["early_velocity_phase"])==(key[0],task_id,early_phase))
        assert expected_prehold_sha256==prior["hold_fit"]["raw_history_sha256"]
        return prior
    monkeypatch.setattr(both,"run",replay)
    assert both.second_case(("baseline",.5))["integrated"]["passed_sampled_task"] is False


def test_missing_confirmation_does_not_become_zero_latency():
    controls=both.frozen("embodiment-fixture-integral-v1.json",both.FIRST_SHA256)
    rows=[dict(task_id=t,**deepcopy(c)) for t in (both.FIRST,both.SECOND) for c in controls["cases"]]
    rows[0]["integrated"]["at_4s"]=None
    result=both.summarize(rows)
    assert result["paired_latency"]["matched"]==4
    assert result["integrated"]["terminal_observations"]==7
    assert sum(c["change_s"] is None for c in result["paired_latency"]["cells"])==4
    with pytest.raises(ValueError,match="distinct"):
        both.summarize(rows[:-1])
    assert both.digest(both.RULE)==both.INTEGRAL_RULE_SHA256
