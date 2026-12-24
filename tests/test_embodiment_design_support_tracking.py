import pytest
from projects.manipulator import embodiment_design_support_tracking as pilot


def endpoint(q):
    return dict(ik=dict(q_rad=q,goal_error_m=.00001),mechanics=dict(q_sha256=pilot.source.digest(q)))


def test_reference_preserves_rest_endpoints_and_midpoint():
    seed=[0.]*6
    q=[.1,-.3,.2,0.,0.,.05]
    motion=pilot.reference(seed,endpoint(q))
    a,m,b=[motion["samples"][i] for i in (0,4,8)]
    assert (a["time_s"],m["time_s"],b["time_s"]) == (0.,.125,.25)
    assert a["q_rad"]==seed and b["q_rad"]==q and m["q_rad"]==[x/2 for x in q]
    assert a["qd_rad_s"]==b["qd_rad_s"]==a["qdd_rad_s2"]==b["qdd_rad_s2"]==[0.]*6
    bad=endpoint(q)
    bad["mechanics"]["q_sha256"]="wrong"
    with pytest.raises(ValueError,match="endpoint"):
        pilot.reference(seed,bad)


def test_no_command_no_plant_and_source_validation(tmp_path):
    assert pilot.execute(None,None,None,None,None,{})==dict(status="abstained",run=None)
    assert pilot.execute(None,None,None,[1,2,3],None,{})==dict(status="no_scored_endpoint",run=None)
    with pytest.raises(ValueError,match="Absent"):
        pilot.execute(None,None,None,None,{}, {})
    file=tmp_path/"source"
    file.write_text("{}")
    with pytest.raises(ValueError,match="report"):
        pilot.study(file)


def test_static_success_cannot_replace_dynamic_result(monkeypatch):
    seed=[0.]*6
    q=[.05]*6
    goal=[.4,.1,0.]
    executed={"completed":True,"goal_pass":False}
    def replay(arm,motion,target,cap):
        assert motion["samples"][0]["q_rad"]==seed and target==goal and cap==4.
        return executed
    def evaluate(arm,rigid,stress,displacement):
        assert rigid is executed and (stress,displacement)==(100000.,5e-7)
        return dict(status="fail")
    monkeypatch.setattr(pilot.beam.tracking,"replay",replay)
    monkeypatch.setattr(pilot.beam,"evaluate",evaluate)
    result=pilot.execute(None,seed,goal,goal,endpoint(q),pilot.source.CAPS)
    assert result["status"]=="fail" and result["static_goal_error_m"]<.001
