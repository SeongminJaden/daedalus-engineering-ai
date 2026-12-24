import json
import numpy as np
import pytest
from projects.manipulator import embodiment_sequential_augmentation as study


@pytest.fixture(scope="module")
def inputs():
    parent=study.source.study()
    arm=study.source.panel.prior._changed_forearm_length(study.source.panel.prior.build_arm(),-.02)
    train=json.loads((study.source.gate.data/study.source.bc.TRAIN).read_bytes())
    return arm,parent["rows"][0],train,study.source.bc.teacher()


def test_fit_excludes_evaluation_and_reproduces_ridge(inputs,monkeypatch):
    arm,record,train,teacher=inputs
    model,extra,rows=study.augment(*inputs)
    assert len(rows)==28 and len({r["q_rad"] for r in extra})==8
    assert set(study.GOALS).isdisjoint({tuple(r["goal_xyz"]) for r in rows})
    x=np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in rows])
    y=np.array([r["action_m"] for r in rows])
    w=np.array(model["weights"])
    np.testing.assert_allclose(x.T@(y-x@w),study.source.bc.RIDGE*(w-record["model"]["weights"]),atol=1e-13)
    monkeypatch.setattr(study,"GOALS",((9.,9.,9.),))
    assert study.augment(*inputs)[0]==model
    assert study.source.digest(record["model"])==record["model_sha256"]


@pytest.mark.parametrize("pass_first",[False,True])
def test_gate_after_achieved_or_blocked(inputs,monkeypatch,pass_first):
    arm,record,_,_=inputs
    achieved=[x+.0001 for x in study.TASK["seed_q_rad"]]
    velocity=[.003]*6
    requests=[]; starts=[]
    def gate(model,req,design):
        requests.append(req)
        return {"command_m":req["goal_xyz"]}
    monkeypatch.setattr(study.source,"issue",gate)
    monkeypatch.setattr(study.source.panel.prior,"retarget",lambda a,q,c,g:dict(q_rad=q,status="converged",within_limits=True))
    def leg(a,q,v,end,g):
        starts.append((q,v))
        return dict(completed=True,trace=[dict(q_rad=achieved,qd_rad_s=velocity)])
    monkeypatch.setattr(study.sequential,"leg",leg)
    monkeypatch.setattr(study.sequential.schedule.parent.beam,"evaluate",lambda *args:dict(status="pass" if pass_first else "fail"))
    out=study.route(arm,record["model"],[])
    if pass_first:
        assert starts[1]==(achieved,velocity) and requests[1]["tool_xyz"]==study.forward_kinematics(arm,achieved).tool_position().tolist()
    else:
        assert len(requests)==1 and out["rows"][1]["status"]=="blocked_by_prior_waypoint"


def test_training_split_rejected(inputs):
    arm,record,train,teacher=inputs
    corrupted=dict(record,training_records=[dict(record["training_records"][0],split="test")])
    with pytest.raises(ValueError,match="lineage"):
        study.augment(arm,corrupted,train,teacher)
