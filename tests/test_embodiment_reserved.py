import json
import pytest

from projects.manipulator import embodiment_reserved as reserved


def test_reserved_scores_only_frozen_pairs_and_reproduces(monkeypatch):
    calls=[]
    actual = reserved.settling_rows
    def trace(policy,demo,*args,**kwargs):
        calls.append((demo.stem,kwargs["length_changes"],kwargs["strategies"]))
        yield from actual(policy,demo,*args,**kwargs)
    monkeypatch.setattr(reserved,"settling_rows",trace)
    rows=list(reserved.reserved_rows())
    path=reserved.ROOT/"embodiment-reserved-v1.jsonl"
    assert rows==[json.loads(s) for s in path.read_text().splitlines()]
    assert calls==[(f"vertical_approach-{i:02}",(delta,),(True,)) for i in (1,2) for delta in (-.02,0.)]
    assert len({r["row_id"] for r in rows})==4


def test_tampered_selection_prevents_scoring(tmp_path,monkeypatch):
    path=tmp_path/"frozen.json"
    path.write_text("{}")
    monkeypatch.setattr(reserved,"settling_rows",lambda *args,**kw:pytest.fail("scored"))
    with pytest.raises(ValueError,match="digest"):
        next(reserved.reserved_rows(path))


def test_failed_outcome_retained(monkeypatch):
    original=reserved.settling_rows
    def failure(*args,**kw):
        for row in original(*args,**kw):
            yield dict(row,settled_and_sampled_torque_pass=False)
    monkeypatch.setattr(reserved,"settling_rows",failure)
    assert not next(reserved.reserved_rows())["combined_pass"]
