import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_bayonet_second_posture_replay as study


def test_archive_reproduction():
    data=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert data.encode()==study.ARCHIVE.read_bytes()


def test_static_selection_required():
    screen=json.loads(study.postures.ARCHIVE.read_bytes())
    screen["rows"][screen["selected_index"]]["checks"]["torque"]=False
    with pytest.raises(ValueError,match="Invalid static endpoint"):
        study.selected_endpoint(screen)


def test_continuity_and_measured_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    history=study.source.radial.previous.pinned(study.duration.ARCHIVE,study.postures.SHA)
    control,=[r["run"] for r in history["rows"] if r["ticks"]==study.TICKS]
    r=d["run"]
    assert study.prep.baseline.parity.state(r["trace"][0])==study.prep.baseline.parity.state(control["trace"][0])
    assert r["trace"][-1]["reference_q_rad"]==d["endpoint_q_rad"]!=control["trace"][-1]["reference_q_rad"]
    assert d["control"]["trace_sha256"]==control["trace_sha256"] and d["decision"]==history["decision"]
    assert d["run"]["trace_sha256"]==study.source.digest(r["trace"])
    cmds=[x["command"] for x in r["trace"] if x["command"]]
    for c in cmds:
        np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-3.5,3.5))
    assert sum(max(map(abs,c["requested_nm"]))>3.5 for c in cmds)==r["clipped_commands"]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    goal=d["request"]["goal_xyz"]
    assert math.dist(forward_kinematics(arm,r["trace"][-1]["q_rad"]).tool_position(),goal)==pytest.approx(r["trace"][-1]["error_m"])
    assert d["passed"]==all(d["gates"].values())
    assert d["placement_release"]==(study.prep.baseline.parity.state(r["trace"][-1]) if d["passed"] else None)
    assert d["posture_transition"] is d["contact"] is None
