import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_bayonet_wall_posture_handoff as study


def test_byte_archive():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_invalid_or_blocked_placement():
    data=json.loads(study.positioning.ARCHIVE.read_bytes())
    data["placement_release"]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError):
        study.release(data)
    data["passed"]=False
    assert study.release(data) is None


def test_state_force_and_fixture_witnesses():
    d=json.loads(study.ARCHIVE.read_bytes())
    upstream=study.source.radial.previous.pinned(study.positioning.ARCHIVE,study.SHA)
    assert d["start"]==upstream["placement_release"]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    normal,plane=np.array(d["normal"]),np.array(d["plane_m"])
    force=d["endpoint"]["force"]
    lo,hi=force["interval"]["bounds_n"]
    for f in (lo,hi):
        assert np.max(np.abs(np.array(force["gravity_nm"])+f*np.array(force["slopes_m"])))<=3.5+1e-12
    state=d["start"]
    for phase in (d["movement"],d["hold"]):
        if phase is None:
            break
        run=phase["run"]
        assert study.transfer.choice.parent.prefix.state(run["trace"][0])==state
        assert study.source.digest(run["trace"])==run["trace_sha256"]
        depths=[float(normal@(forward_kinematics(arm,r["q_rad"]).tool_position()-plane)) for r in run["trace"]]
        np.testing.assert_allclose(depths,phase["fixture"]["depth_m"],atol=1e-14,rtol=0)
        state=study.transfer.choice.parent.prefix.state(run["trace"][-1])
    assert (d["handoff"] is not None)==(d["status"]=="released")
    assert d["contact"] is None
