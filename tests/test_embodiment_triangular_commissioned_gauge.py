import json

import pytest

from projects.manipulator import embodiment_triangular_commissioned_gauge as subject


def test_reproduction():
    data=json.dumps(subject.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)
    assert (data+"\n").encode()==subject.ARCHIVE.read_bytes()


def test_commission_and_handoffs():
    report=json.loads(subject.ARCHIVE.read_text())
    parent=subject.source.radial.previous.pinned(subject.commissioning.ARCHIVE,subject.COMMISSION_SHA)
    assert report["design_sha256"]==parent["properties"]["4.0"]["design_sha256"]
    state=subject.release(parent["candidate"])
    assert report["own_commissioned_state"]==state
    for leg in report["approach"]:
        assert leg["start"]==state
        state=subject.prep.baseline.parity.state(leg["run"]["trace"][-1]) if leg["status"]=="passed" else None
    assert state==report["achieved_task_start"]
    assert len(report["cases"])==3
    for case in report["cases"].values():
        revised=case["revised"]
        assert revised["start"]==state
        if state is None:
            assert revised["status"]=="blocked" and revised["run"] is None
        if revised["run"]:
            run=revised["run"]
            assert subject.prep.baseline.parity.state(run["trace"][0])==state
            assert subject.source.digest(run["trace"])==run["trace_sha256"]
            assert (revised["status"]=="passed")==all(revised["gates"].values())
            assert run["clipped_commands"]==sum(bool(r["command"]["clipped_joints"]) for r in run["trace"] if r["command"])


def test_invalid_release():
    evidence=subject.source.radial.previous.pinned(subject.commissioning.ARCHIVE,subject.COMMISSION_SHA)
    candidate=evidence["candidate"]
    candidate["hold"]["checks"]["unclipped"]=False
    assert subject.release(candidate) is None
    candidate["released_state"]["q_rad"][0]+=.001
    with pytest.raises(ValueError,match="handoff"):
        subject.release(candidate)
