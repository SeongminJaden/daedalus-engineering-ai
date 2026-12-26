import json

import pytest

from projects.manipulator import embodiment_raised_triangle_route as route


def test_reproducible():
    assert (json.dumps(route.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==route.ARCHIVE.read_bytes()


def test_control_parity_and_no_reset():
    data=json.loads(route.ARCHIVE.read_text())
    control=route.source.radial.previous.pinned(route.old.ARCHIVE,route.RESULT_SHA)
    for w,case in data["routes"].items():
        independent=control["cases"][w]
        first,*rest=case["legs"]
        assert first["run"]==independent["marks"][0]["run"]
        start=route.handoff(first,independent["marks"][0]["start"])
        assert len(rest)==2
        for i,leg in enumerate(rest,1):
            assert leg["goal_m"]==independent["marks"][i]["goal_m"]
            assert leg["scheduled_deadline_s"]==(i+1)*.75
            assert leg["start"]==start
            if start is None:
                assert leg["status"]=="blocked" and leg["policy"] is None and leg["run"] is None
            else:
                assert start!=first["start"]
            start=route.handoff(leg,start)


def test_failure_blocks_and_tamper_is_refused():
    record=json.loads(route.ARCHIVE.read_text())["routes"]["3.5"]["legs"][0]
    record["status"]="failed"
    assert route.handoff(record,record["start"]) is None
    record["run"]["trace"][-1]["qd_rad_s"][0]+=.00001
    with pytest.raises(ValueError,match="trace"):
        route.handoff(record,record["start"])
