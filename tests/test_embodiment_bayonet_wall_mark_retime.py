import json
import numpy as np
from projects.manipulator import embodiment_bayonet_wall_mark_retime as study


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()


def test_common_start_and_scaled_reference():
    result = json.loads(study.ARCHIVE.read_bytes())
    old = study.source.radial.previous.pinned(study.mark.ARCHIVE,study.SHA)
    slow = result["run"]["trace"]
    fast = old["first_mark"]["run"]["trace"]
    assert study.mark.prep.baseline.parity.state(slow[0]) == old["start"]
    assert result["decision"] == old["first_mark"]["decision"]
    assert result["ik_sha256"] == study.source.digest(old["first_mark"]["ik"])
    for a,b in zip(slow[::2],fast,strict=True):
        np.testing.assert_array_equal(a["reference_q_rad"],b["reference_q_rad"])
    assert len(slow)==33 and result["original_deadline_error_m"]==slow[16]["error_m"]


def test_torque_margins_and_handoff():
    d=json.loads(study.ARCHIVE.read_bytes())
    r=d["run"]
    commands=[row["command"] for row in r["trace"] if row["command"]]
    cap=d["limits"]["torque_cap_nm"]
    peaks=[max(map(abs,c["requested_nm"])) for c in commands]
    assert sum(p>cap for p in peaks)==r["clipped_commands"]
    for c in commands:
        np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-cap,cap))
    assert max(peaks)==r["peak_requested_nm"] and study.source.digest(r["trace"])==r["trace_sha256"]
    gates=d["mark_gates"]
    assert gates.keys()==d["original"]["checks"].keys() and d["passed"]==all(gates.values())
    assert d["handoff"]==(study.mark.prep.baseline.parity.state(r["trace"][-1]) if d["passed"] else None)
    assert d["contact"] is None
