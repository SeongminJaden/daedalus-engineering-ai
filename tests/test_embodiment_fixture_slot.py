import pytest
from projects.manipulator import embodiment_fixture_slot as slot


def test_only_first_slot_and_locked_arms():
    for role in slot.ROLES:
        _,task,design=slot.inputs(role)
        assert task["task_id"]=="staggered_slots-01" and task["split"]=="reserved"
        assert design["qualified_for_replay"] and role==design["role"]
    with pytest.raises(ValueError,match="origin"):
        slot.case(("baseline",.25))


def test_unqualified_input_keeps_assignment_without_live_replay(monkeypatch):
    arm,task,design=slot.inputs("baseline")
    monkeypatch.setattr(slot,"inputs",lambda role:(arm,task,dict(design,qualified_for_replay=False)))
    monkeypatch.setattr(slot,"run_loaded",lambda *args:pytest.fail("Unexpected replay"))
    case=slot.case(("baseline",.5))
    assert case["task_id"]==slot.TASK and not case["passed_sampled_task"]
    assert case["status"]=="unassessed_qualification_failed"


def test_frozen_archive_digest_guard(monkeypatch):
    monkeypatch.setattr(slot,"ARCHIVE_SHA256","wrong")
    with pytest.raises(ValueError,match="digest"):
        slot.inputs("candidate")
