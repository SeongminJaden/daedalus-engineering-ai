import pytest
from projects.manipulator import embodiment_fixture_refit_stations as stations


def test_common_origins_compared_and_failure_retained(monkeypatch):
    rows=stations.load_second()
    assert len(rows)==4 and sum(r["passed_sampled_task"] for r in rows)==3
    calls=[]
    def run(key,early_phase,hold_phase,task_id):
        assert task_id==stations.FIRST and early_phase==hold_phase and key[1]
        calls.append((task_id,key[0],early_phase))
        return next(r for r in rows if r["role"]==key[0] and r["early_velocity_phase"]==early_phase)
    monkeypatch.setattr(stations,"run",run)
    all_rows=[stations.first((role,p)) for role in stations.ROLES for p in stations.PHASES]+rows
    assert len(set(calls))==4
    assert [r["passed"] for r in stations.aggregate(all_rows)]==[4,2]
    with pytest.raises(ValueError,match="distinct"):
        stations.aggregate(all_rows[:-1]+[all_rows[0]])


def test_frozen_rule_and_archive(monkeypatch):
    assert stations.digest(stations.RULE)==stations.RULE_SHA256
    monkeypatch.setattr(stations,"ARCHIVE_SHA256","wrong")
    with pytest.raises(ValueError,match="digest"):
        stations.load_second()
