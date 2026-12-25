import json
import numpy as np
import pytest
from projects.manipulator import embodiment_lateral_rotor_replay as rotor
from projects.manipulator import embodiment_bayonet_contact_timestep as study


def test_complete_archive_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_common_release_clocks_and_independent_differences():
    d=json.loads(study.ARCHIVE.read_bytes())
    original=study.source.radial.previous.pinned(study.parent.ARCHIVE,study.SHA)
    a,b=original["trace"],d["refined"]["trace"]
    assert d["baseline_trace_sha256"]==study.source.digest(a)
    assert a[0]==b[0]
    assert [s["tick"] for s in a]==[s["tick"] for s in b]==list(range(301))
    assert b[-1]["command"] is None
    for key,metric in (("q_rad","max_q_change_rad"),("qd_rad_s","max_qd_change_rad_s"),("force_n","max_force_change_n")):
        assert np.max(abs(np.array([s[key] for s in a])-np.array([s[key] for s in b])))==d[metric]
    assert max(abs(x-y) for s,t in zip(a[:-1],b[:-1],strict=True) for x,y in
               zip(s["command"]["applied_nm"],t["command"]["applied_nm"],strict=True))==d["max_applied_torque_change_nm"]


def test_complete_gates_and_no_motor_command_at_endpoint():
    d=json.loads(study.ARCHIVE.read_bytes())
    r=d["refined"]
    assert r["status"]=="completed" and r["applied_peak_nm"]<=3.5 and not r["tripped"]
    traces=r["trace"]
    last=traces[-2]["command"]["target_n"]
    assert all(abs(x["force_n"]-(x["command"]["target_n"] if x["command"] else last)) <= .03 for x in traces[-51:])
    for key in ("raw_pass","original_guarded_pass","adaptive_target_pass"):
        assert r[key]==d["baseline"][key]
    assert not r["raw_pass"] and not r["original_guarded_pass"] and r["adaptive_target_pass"]
