import json

import pytest

from projects.manipulator import embodiment_triangular_fixture_decision as study


def test_reproduction_and_caps():
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert [d["scenarios"][n]["pooled"]["minimum_mass_choice"] for n in study.SCENARIOS]==["3.5","3.5","3.5","4.0",None]
    assert d["scenarios"]["registered"]["pooled"]["frontier"]==["3.5","4.0"]
    assert d["scenarios"]["combined_reserves"]["fixed_choice_raised"] is None


def test_missing_failed_and_heldout_isolation():
    d=study.audit()["designs"]["3.5"]
    dev=study.score(d,("triangular",),study.SCENARIOS["registered"])
    del d["fixtures"]["raised"]["1"]
    assert study.score(d,study.FIXTURES,study.SCENARIOS["registered"])["status"]=="unassessed"
    d["fixtures"]["raised"]["0"].update(status="abstained",metrics=None)
    score=study.score(d,study.FIXTURES,study.SCENARIOS["registered"])
    assert "raised/0/abstained" in score["failures"] and score["status"]=="failed"
    assert study.score(d,("triangular",),study.SCENARIOS["registered"])==dev


def test_source_and_fabricated_success_refused(monkeypatch):
    monkeypatch.setitem(study.PINS,"raised-triangle-transfer","a"*64)
    with pytest.raises(ValueError,match="Changed source"):
        study.load("raised-triangle-transfer")
    with pytest.raises(ValueError,match="lacks a trace"):
        study.mark([],{},"passed",None,{})
