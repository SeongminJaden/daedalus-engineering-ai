import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_bayonet_wall_second_mark as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()


def test_tampered_or_absent_handoff():
    prefix=json.loads(study.choice.ARCHIVE.read_bytes())
    prefix["handoff"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError,match="release"):
        study.checked_handoff(prefix)
    for row in prefix["rows"]:
        row["gates"]["unclipped"]=False
    prefix.update(selected_ticks=None,handoff=None)
    assert study.checked_handoff(prefix) is None


def test_request_and_state_continuity():
    d=json.loads(study.ARCHIVE.read_bytes())
    prefix=study.source.radial.previous.pinned(study.choice.ARCHIVE,study.SHA)
    init=study.checked_handoff(prefix)
    assert init["run"]["trace_sha256"]==d["first_mark_trace_sha256"]
    assert d["start"]==prefix["handoff"] and any(d["start"]["qd_rad_s"])
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    np.testing.assert_allclose(d["request"]["tool_xyz"],forward_kinematics(arm,d["start"]["q_rad"]).tool_position(),atol=1e-14,rtol=0)
    assert d["request"]["goal_xyz"]==[.457,.183,.026]
    r=d["second_mark"]["run"]
    if r:
        assert study.prep.baseline.parity.state(r["trace"][0])==d["start"]
        assert study.source.digest(r["trace"])==r["trace_sha256"]
        assert r["passed"]==all(r["checks"].values())
        for row in r["trace"]:
            c=row["command"]
            if c:
                np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-3.5,3.5))
        assert d["placement_release"]==(study.prep.baseline.parity.state(r["trace"][-1]) if r["passed"] else None)
    else:
        assert d["placement_release"] is None
    assert d["contact"] is d["posture_transition"] is None
