import json
import numpy as np
import pytest

from projects.manipulator import embodiment_axial_registration_probe as probe


def test_pinned_regeneration_without_fitting(monkeypatch):
    def forbidden(*args):
        pytest.fail("Evaluation may not fit a model")
    monkeypatch.setattr(probe.axis, "fit", forbidden)
    monkeypatch.setattr(probe.axis.learned, "fit", forbidden)
    report = probe.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == probe.ARCHIVE.read_bytes()


def test_relative_marks_shared_world_goals_and_actual_handoffs():
    d = json.loads(probe.ARCHIVE.read_text())
    goals = np.asarray(d["goals_m"])
    np.testing.assert_allclose(goals[0]-d["anchor_m"], [0,.024,0],rtol=0,atol=1e-15)
    np.testing.assert_allclose(goals[1]-goals[0], [.011,-.007,.005],rtol=0,atol=1e-15)
    for policies in d["cases"].values():
        assert policies["axis"][0]["start"]==policies["octant"][0]["start"]
        for rows in policies.values():
            assert [r["goal_m"] for r in rows]==d["goals_m"]
            first,second=rows
            if first["status"]=="passed":
                terminal=first["outcome"]["run"]["trace"][-1]
                assert second["start"]=={k:terminal[k] for k in probe.rail.STATE}
            else:
                assert second["status"]=="blocked" and second["outcome"] is None


def test_repeated_displacement_and_blocked_query():
    with pytest.raises(ValueError, match="Overlapping"):
        probe.axis.edge.reject_overlap([.1,.224,.3],[.1,.2,.3],([],[[0,.024,0]]))
    calls=[]
    def abstain(state,goal):
        calls.append(goal)
        return dict(status="abstained",run=None)
    result=probe.ordered({},[[0,1,0],[0,1,1]],abstain)
    assert calls==[[0,1,0]] and result[1]["status"]=="blocked"
