import json

import pytest

from projects.manipulator import embodiment_raised_triangle_16 as m


def test_exact_regeneration():
    output=json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert output.encode()==m.ARCHIVE.read_bytes()


def test_registered_clocks_and_handoffs():
    data=json.loads(m.ARCHIVE.read_text())
    baseline=m.source.radial.previous.pinned(m.previous_schedule.ARCHIVE,m.BASE_SHA)
    for wall,r in data["routes"].items():
        ref=baseline["routes"][wall]["replayed_legs"]
        assert r["schedules"]["20"]==m.summarize(ref,20)
        state=ref[0]["start"]
        for i,leg in enumerate(r["replayed_legs"]):
            assert leg["site"]==ref[i]["site"] and leg["goal_m"]==ref[i]["goal_m"]
            assert leg["deadline_s"]==(i+1)*.5
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is None
            state=m.terminal(leg,state,16)
        assert r["shortest_ticks"]==m.shortest(r["schedules"])


def test_fail_closed_and_timing_tamper():
    failed={"statuses":["passed","excluded","blocked"]}
    assert m.shortest({"16":failed,"20":failed}) is None
    leg=json.loads(m.ARCHIVE.read_text())["routes"]["3.5"]["replayed_legs"][0]
    leg["run"]["ticks"]=24
    with pytest.raises(ValueError,match="schedule"):
        m.terminal(leg,leg["start"],16)
