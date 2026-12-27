import math
from projects.manipulator import embodiment_frame_pan_midpoint as study


def test_fixed_midpoint_geometry():
    direct=study.io.pinned(study.DIRECT)
    start,goal=direct["tool_m"],direct["registration"]["goal_m"]
    mid,last=study.goals(start,goal)
    assert last==goal
    assert math.isclose(math.dist(start,mid),math.dist(mid,last),abs_tol=1e-12)
    assert .075 < math.dist(mid,last) < .076


def test_blocked_or_excluded_cannot_query_or_execute():
    def forbidden(*args):
        raise AssertionError("Cannot evaluate this stage")
    for state,gate,reason in ((None,None,"blocked_predecessor"),({},dict(admitted=False),"excluded")):
        row,end=study.attempt([0.,0.,0.],state,gate,forbidden,forbidden)
        assert row["status"]==reason and row["physical"] is None and end is None


def test_failed_first_physical_check_blocks_successor():
    cmd=[.1,.2,.3]
    row,end=study.attempt(cmd,{"q_rad":[1.]},{"admitted":True},lambda:dict(adapted=cmd,frozen=cmd),
                          lambda command:(dict(status="static_fail"),None))
    assert row["status"]=="static_fail" and end is None
    blocked,_=study.attempt(cmd,end,None,None,None)
    assert blocked["status"]=="blocked_predecessor"
