import pytest
from projects.manipulator import embodiment_design_support_factorial as experiment


def test_difference_of_contrasts_and_missing_measurement():
    assert experiment.interaction([.5, .75, .625, 1.]) == .125
    assert experiment.interaction([2,2,1,2]) == 1
    assert experiment.interaction([1.,2.,3.,None]) is None


def test_gate_abstains_before_inverse_kinematics(monkeypatch):
    def forbidden(*args):
        pytest.fail("Unexpected inverse kinematics")
    monkeypatch.setattr(experiment.source.panel.prior,"retarget",forbidden)
    monkeypatch.setattr(experiment.source,"issue",lambda *args:{"command_m":None})
    req=dict(tool_xyz=[0.,0.,0.],goal_xyz=[1.,0.,0.])
    assert experiment.crossed(None,"design",{"support":[]},[],req["goal_xyz"],req)==(
        {"command_m":None},None,None,"abstained")
    with pytest.raises(ValueError,match="fitting"):
        experiment.crossed(None,"design",{"support":[[1.,0.,0.]]},[],req["goal_xyz"],req)


def test_crossed_replay_receives_requested_seed_and_goal(monkeypatch):
    seed,goal,command=[.2]*6,[.5,.1,.02],[.499,.099,.02]
    req=dict(tool_xyz=[0.,0.,0.],goal_xyz=goal)
    monkeypatch.setattr(experiment.source,"issue",lambda *args:{"command_m":command})
    def ik(arm,s,c,g):
        assert (s,c,g)==(seed,command,goal)
        return dict(q_rad=[.25]*6,status="converged",within_limits=True)
    def replay(arm,s,q,g,ticks):
        assert (s,q,g,ticks)==(seed,[.25]*6,goal,16)
        return {"terminal_task_error_m":.0004}
    monkeypatch.setattr(experiment.source.panel.prior,"retarget",ik)
    monkeypatch.setattr(experiment.duration,"replay",replay)
    monkeypatch.setattr(experiment.duration.parent.beam,"evaluate",lambda *args:{"status":"pass"})
    assert experiment.crossed(None,"design",{"support":[]},seed,goal,req)[-1]=="pass"


def test_source_digest_refusal(tmp_path):
    p=tmp_path/"input"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        experiment.study(p,p,p)
