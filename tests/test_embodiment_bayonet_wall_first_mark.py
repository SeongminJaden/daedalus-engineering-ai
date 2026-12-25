import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_bayonet_wall_first_mark as study


def test_regeneration():
    raw = json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert raw.encode() == study.ARCHIVE.read_bytes()


def test_hold_failure_and_release_tampering_refused():
    read = lambda: json.loads(study.prep.ARCHIVE.read_bytes())
    prefix = read()
    prefix["hold"]["checks"]["tracking"] = False
    with pytest.raises(ValueError,match="Unqualified"):
        study.checked_release(prefix)
    prefix = read()
    prefix["release"]["qd_rad_s"] = [0.]*6
    with pytest.raises(ValueError,match="Discontinuous"):
        study.checked_release(prefix)


def test_actual_request_start_and_terminal_gate():
    d = json.loads(study.ARCHIVE.read_bytes())
    prefix = study.source.radial.previous.pinned(study.prep.ARCHIVE,study.PREFIX_SHA)
    assert d["start"] == prefix["release"] and any(d["start"]["qd_rad_s"])
    assert d["start_sha256"] == study.source.digest(d["start"])
    donor = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm = study.source.transfer.wall.section_arm(donor,(40,80,4.))
    np.testing.assert_allclose(d["request"]["tool_xyz"],forward_kinematics(arm,d["start"]["q_rad"]).tool_position(),atol=1e-14,rtol=0)
    assert d["request"]["goal_xyz"] == prefix["goals_m"][0]
    row = d["first_mark"]
    if row["run"]:
        r = row["run"]
        assert study.prep.baseline.parity.state(r["trace"][0]) == d["start"]
        assert r["trace_sha256"] == study.source.digest(r["trace"])
        assert r["passed"] == all(r["checks"].values())
        assert d["next_state"] == (study.prep.baseline.parity.state(r["trace"][-1]) if r["passed"] else None)
    else:
        assert d["next_state"] is None
    assert d["second_mark"]["run"] is d["contact"] is None


def test_clipping_alone_blocks_second_mark():
    d = json.loads(study.ARCHIVE.read_bytes())
    r = d["first_mark"]["run"]
    commands = [s["command"] for s in r["trace"] if s["command"]]
    cap = d["limits"]["torque_cap_nm"]
    peaks = [max(map(abs,c["requested_nm"])) for c in commands]
    for command in commands:
        np.testing.assert_array_equal(command["applied_nm"],np.clip(command["requested_nm"],-cap,cap))
    assert sum(peak > cap for peak in peaks) == r["clipped_commands"] == 7
    assert len(commands) == 16 and max(peaks) == r["peak_requested_nm"]
    assert [name for name,passed in r["checks"].items() if not passed] == ["unclipped"]
    assert d["next_state"] is None and d["second_mark"]["status"] == "blocked"
