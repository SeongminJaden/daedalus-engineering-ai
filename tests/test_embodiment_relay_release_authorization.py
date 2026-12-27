import math
import pytest


def test_missing_failed_and_changed_states_have_distinct_authorizations():
    from projects.manipulator import embodiment_relay_release_authorization as study
    checks=dict.fromkeys(study.GATES,True)
    target={k:[0.]*6 for k in ("q_rad","qd_rad_s","reference_q_rad")}
    actual=dict(target,qd_rad_s=[.01]*6)
    assert not study.authorize(checks,True,target,target)["archived_execution_reusable"]
    assert study.authorize(checks,True,target,target,same_execution_contract=True)["archived_execution_reusable"]
    assert not study.authorize(checks,True,actual,target,same_execution_contract=True)["archived_execution_reusable"]
    fresh=study.authorize(checks,True,actual,target)
    assert fresh["reinitialize_from"]==actual and not fresh["archived_execution_reusable"]
    for short,complete,state in ((dict(checks,stress_cap=False),True,actual),
                                 (dict(checks,stock=None),True,actual),(checks,False,actual),(checks,True,None)):
        gate=study.authorize(short,complete,state,target)
        assert gate["status"]=="withheld" and gate["reinitialize_from"] is None


def test_archived_peak_withholds_every_successor_operation(monkeypatch):
    from projects.manipulator import embodiment_relay_release_authorization as study
    def forbidden(*args,**kwargs):
        pytest.fail("Withheld successor evaluated")
    monkeypatch.setattr(study.cap.loaded,"movement",forbidden)
    monkeypatch.setattr(study.sim.source.radial.bc,"solve_position",forbidden)
    monkeypatch.setattr(study.cap.indicator.previous,"infer",forbidden)
    r=study.audit()
    assert r["offending_ticks"]==list(range(3,16))
    assert r["authorization"]["failed"]==["stress_cap"]
    assert all(v is None for v in r["successor"].values())
    diag=r["diagnostic"]
    assert diag["request_change_m"]==pytest.approx(math.dist(diag["achieved"]["tool_m"],diag["archived"]["tool_m"]))
    assert diag["max_abs_qdd_change_rad_s2"]>0


def test_pinned_authorization_archive():
    import hashlib
    import json
    from pathlib import Path
    from projects.manipulator import embodiment_relay_release_authorization as study

    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-relay-release-authorization-v1.json"
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="0c69cf0d0c9b302c400a6b5de95eccc18174fae4bf5618faa3c8e66f59c4930a"
    assert study.audit()==json.loads(raw)
