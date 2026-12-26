import pytest


def test_select_before_inference_and_never_retry(monkeypatch):
    from projects.manipulator import embodiment_socket_registration as study
    registry=study.previous.registry
    observed=[]
    def instrument():
        hist,train,query,*rest=registry()
        def count(tool,goal):
            observed.append((tool,goal))
            return query(tool,goal)
        return hist,train,count,*rest
    monkeypatch.setattr(study.previous,"registry",instrument)
    result=study.audit()
    p=result["registration"]["body"]
    assert result["registration"]["sha256"]==study.io.digest(p)
    assert [c["eligible"] for c in p["candidates"]]==[False,False,False,True]
    assert p["selected_goal_m"]==[.410,.289,.052]
    assert [g for _,g in observed]==[p["selected_goal_m"]]*2
    assert observed[0][0]!=observed[1][0]
    assert all(r["status"]=="abstained" and r["assessment"]["passed"] is None for r in result["rows"])
    assert result["selected_design"] is None


def test_changed_choice_rejected_even_if_rehashed():
    from projects.manipulator import embodiment_socket_registration as study
    p=dict(candidates=[dict(goal_m=[1,2,3],eligible=True),dict(goal_m=[4,5,6],eligible=True)],
           selected_goal_m=[4,5,6])
    with pytest.raises(ValueError,match="registration"):
        study.execute(dict(body=p,sha256=study.io.digest(p)),[],None,None,None)
