import json
import numpy as np
import pytest
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_wall_commission_retime as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_same_joint_curve_distinct_time_law():
    d=json.loads(study.ARCHIVE.read_bytes())
    old=study.source.radial.previous.pinned(study.baseline.ARCHIVE,study.SHA)
    short=old["movement"]["trace"]
    long=d["movement"]["trace"]
    assert study.baseline.parity.state(short[0])==study.baseline.parity.state(long[0])
    assert len(long)==129 and len(short)==65
    for a,b in zip(short,long[::2],strict=True):
        assert a["reference_q_rad"]==pytest.approx(b["reference_q_rad"],abs=1e-14)
    assert long[64]["reference_q_rad"]!=long[-1]["reference_q_rad"]
    ends=[short[0]["reference_q_rad"],short[-1]["reference_q_rad"]]
    for t in (8,16,32,48,56):
        _,speed,a=study.loaded.reference(ends,[64],t)
        _,slow,b=study.loaded.reference(ends,[128],2*t)
        np.testing.assert_allclose(speed,2*slow,rtol=0,atol=1e-14)
        np.testing.assert_allclose(a,4*b,rtol=0,atol=1e-14)


def test_every_motor_clamp_and_handoff_gate():
    d=json.loads(study.ARCHIVE.read_bytes())
    r=d["movement"]
    assert study.source.digest(r["trace"])==r["trace_sha256"]
    cmds=[s["command"] for s in r["trace"] if s["command"]]
    for c in cmds:
        np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-3.5,3.5))
    assert sum(bool(c["clipped_joints"]) for c in cmds)==r["clipped_commands"]
    assert d["failed_movement_gates"]==[k for k in commission.MOTION_GATES if not r["checks"][k]]
    if d["failed_movement_gates"]:
        assert d["release"] is d["hold"] is None and d["positioning_status"]=="blocked_commissioning"
    else:
        h=d["hold"]
        assert study.baseline.parity.state(h["trace"][0])==study.baseline.parity.state(r["trace"][-1])
        assert (d["release"] is not None)==all(h["checks"].values())
    assert d["contact"] is None
