import pytest
from projects.manipulator import embodiment_encoder_drain_drive_panel as panel


def test_observed_selection_and_unknowns():
    r=panel.report()
    both,tighter,drain,limited=r["decisions"]
    assert both["selected_observed"]==drain["selected_observed"]=="ak70"
    assert tighter["selected_observed"] is limited["selected_observed"] is None
    assert both["candidates"]["ak80"]==dict(status="ineligible",failed=[dict(task="encoder",gates=["torque_budget"])],unobserved=["drain"])
    assert drain["candidates"]["ak80"]["status"]=="unknown"
    rows=r["dataset"]["rows"]
    assert len(rows)==4 and len({x["trace_sha256"] for x in rows if x["metrics"]})==3
    missing,=[x for x in rows if x["dynamic_pass"] is None]
    assert missing["metrics"] is missing["checks"] is missing["source"] is None
    assert len({x["release_sha256"] for x in rows if x["drive"]=="ak70"})==1


def test_reject_wrong_velocity_and_budget_relaxation():
    run=dict(trace=[dict(q=[1.],v=[0.])]);run["trace_sha256"]=panel.fmt.digest(run["trace"])
    with pytest.raises(ValueError):
        panel.verify_trace(run,dict(q=[1.],v=[.1]))
    with pytest.raises(ValueError):
        panel.decide(panel.export(),panel.TASKS,3.71)
