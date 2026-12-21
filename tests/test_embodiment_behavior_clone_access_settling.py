import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_access_settling as m


def test_hold_timeout_and_missed_knot(monkeypatch):
    _,_,pair,_,_,arm,_=m.model.source.matched.inputs()
    target=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    monkeypatch.setattr(m,"MAX_HOLD_TICKS",0)
    _,_,result=m.settle(arm,(target,np.zeros(6)),target,4,0.)
    assert result["status"]=="budget_exhausted" and result["confirmed_dwell_s"] is None
    checks=m.knot_checks([dict(time_s=.5*i,task_error_m=.002 if i==1 else 0.) for i in range(4)])
    assert checks["passes_each"]==[True,False,True,True] and not checks["passes_all"]


def test_archive_first_causal_release_and_all_four_errors():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-access-settling-v1.json").read_text())
    m.fb.bc.verify(doc)
    old=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    for hz,r in doc["rates_hz"].items():
        source=old["rates_hz"][hz]
        assert r["handoff_sha256"]==m.fb.bc._digest(source["handoff"])
        hold=r["hold"]
        assert hold["trace"][0]["position_norm_m"]==pytest.approx(source["approach"]["final_command_position_error_m"])
        assert not m.rule.dwell(hold["trace"][:-1])["ever_qualified"]
        assert m.rule.dwell(hold["trace"])["first_confirmed_s"]==hold["confirmed_dwell_s"]
        t=r["settled_task"]
        assert t["knot_checks"]==m.knot_checks(t["knot_errors"])
        assert t["minus_immediate"]==m.replay.prior.difference(t,source["task"])
        assert not r["immediate_knot_checks"]["passes_all"]
