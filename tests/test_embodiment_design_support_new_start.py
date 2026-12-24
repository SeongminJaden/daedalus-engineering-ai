import json

import pytest
from projects.manipulator import embodiment_design_support_new_start as audit


def test_transfer_uses_fixed_model_seed_and_gates(tmp_path, monkeypatch):
    parent=audit.source.study()
    path=tmp_path/"fit.json"
    path.write_text(json.dumps(parent,sort_keys=True,indent=2,allow_nan=False)+"\n")
    def forbidden(*args):
        pytest.fail("Transfer must not fit a model")
    monkeypatch.setattr(audit.source,"fit",forbidden)
    calls=[]
    def mock_replay(arm,seed,end,goal,updates):
        calls.append((tuple(seed),tuple(goal),updates))
        return {}
    monkeypatch.setattr(audit.duration,"replay",mock_replay)
    monkeypatch.setattr(audit.duration.parent.beam,"evaluate",lambda *args: {"status":"fail"})
    result=audit.study(path)
    assert tuple(parent["seed_q_rad"])!=audit.SEED
    assert set(audit.GOALS).isdisjoint(set(audit.source.TRAIN_GOALS)|set(audit.source.TEST_GOALS))
    assert len(result["rows"])==9 and result["eligible"]==[]
    for row in result["rows"]:
        assert row["baseline"]["status"]=="abstained"
        if row["adapted_gate"]["command_m"] is None:
            assert row["adapted"]["dynamic"] is None
        else:
            assert row["adapted"]["ik"]["within_limits"]
    assert calls and all(seed==audit.SEED and updates==16 for seed,goal,updates in calls)


def test_abstention_never_reaches_ik(monkeypatch):
    def forbidden(*args):
        pytest.fail("Unexpected retargeting")
    monkeypatch.setattr(audit.source.panel.prior,"retarget",forbidden)
    assert audit.execution(None,None,None)==dict(status="abstained",ik=None,static=None,dynamic=None)


def test_changed_parent_fails_before_inference(tmp_path):
    path=tmp_path/"fit"
    path.write_text("{}")
    with pytest.raises(ValueError,match="hash"):
        audit.study(path)
