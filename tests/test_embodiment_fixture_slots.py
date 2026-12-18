import pytest
from projects.manipulator import embodiment_fixture_slots as slots


def test_only_second_slot_dispatched_and_first_hash_guard(monkeypatch):
    def capture(key,task_id):
        return (key,task_id)
    monkeypatch.setattr(slots,"case",capture)
    assert slots.second(("candidate",.5))==(("candidate",.5),slots.SECOND)
    monkeypatch.setattr(slots,"FIRST_SHA256","wrong")
    with pytest.raises(ValueError,match="digest"):
        slots.first_rows()


def test_summary_keeps_failed_and_unassessed_entries():
    first=slots.first_rows()
    second=[dict(r,task_id=slots.SECOND) for r in first]
    second[0]=dict(role=second[0]["role"],task_id=slots.SECOND,common_velocity_phase=second[0]["common_velocity_phase"],
                   design_sha256=second[0]["design_sha256"],passed_sampled_task=False,status="unassessed")
    groups=slots.summarize(first+second)
    assert groups[0]["assigned"]==4 and groups[0]["passed"]==3 and groups[0]["terminal_count"]==3
    with pytest.raises(ValueError,match="distinct"):
        slots.summarize(first+second[:-1])
