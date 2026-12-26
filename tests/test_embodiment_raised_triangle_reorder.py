import json

import pytest

from projects.manipulator import embodiment_raised_triangle_reorder as m


def test_regeneration():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_order_and_release():
    data=json.loads(m.ARCHIVE.read_text())
    original=m.source.radial.previous.pinned(m.original_route.ARCHIVE,m.BASE_SHA)
    assert data["zero_based_order"]==[0,2,1]
    for w,r in data["routes"].items():
        first,*tail=r["legs"]
        ref=original["routes"][w]["legs"]
        assert first["run"]==ref[0]["run"] and first["start"]==ref[0]["start"]
        assert r["original_cost"]==m.cost(ref)
        state=m.handoff(first,first["start"])
        for leg,site in zip(tail,(2,1)):
            assert leg["goal_m"]==ref[site]["goal_m"] and leg["site"]==site and leg["start"]==state
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is None
            state=m.handoff(leg,state)
        assert r["alternate_cost"]==m.cost(r["legs"])


def test_tamper_and_censored_cost():
    data=json.loads(m.ARCHIVE.read_text())
    first=data["routes"]["3.5"]["legs"][0]
    first["run"]["trace"][-1]["reference_q_rad"][0]+=.00001
    with pytest.raises(ValueError,match="trace"):
        m.handoff(first,first["start"])
    assert m.cost([{"status":"blocked","run":None}])["peak_requested_nm"] is None
