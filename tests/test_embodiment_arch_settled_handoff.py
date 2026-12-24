import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_settled_handoff as study


def test_archived_continuity_checks_and_clocks():
    report=json.loads(study.ARCHIVE.read_bytes())
    source=json.loads(study.prep.ARCHIVE.read_bytes())
    for f,sha in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    for name,case in report["cases"].items():
        parent=source["cases"][name]
        original=next(r for r in parent["runs"] if r["ticks"]==64)
        assert not original["handoff_eligible"] and case["original_checks"]==original["checks"]
        state=original["terminal"]
        arm=study.prep.task.wall.parent.bc._changed_forearm_length(study.prep.task.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        arm=study.prep.task.wall.section_arm(arm,(40,80,3.5))
        phases=[case["hold"],*(s["run"] for s in case["sites"] if s["run"])]
        for i,phase in enumerate(phases):
            for field in ("q_rad","qd_rad_s","reference_q_rad"):
                assert phase["start"][field]==state[field]
            assert phase["start_tick"]==64+16*i and phase["deadline_s"]==2.5+.5*i
            if i:
                site=case["sites"][i-1]
                np.testing.assert_array_equal(site["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                goal=site["goal_m"]
            else:
                goal=parent["target_tcp_m"]
            state=phase["terminal"]
            assert state["task_error_m"]==pytest.approx(math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),goal))
        hold_end=case["hold"]["terminal"]
        assert case["terminal_joint_error_rad"]==max(abs(np.subtract(hold_end["q_rad"],parent["target_q_rad"])))
        assert case["terminal_speed_rad_s"]==max(map(abs,hold_end["qd_rad_s"]))
        assert case["released"]==all(case["hold"]["checks"].values())


def test_unreleased_handoff_suppresses_requests(monkeypatch):
    def denied(*args):
        pytest.fail("Blocked handoff called the policy")
    monkeypatch.setattr(study.prior,"dispatch",denied)
    rows=study.sequence(None,None,None,[[0,0,0]]*3,None,False,{})
    assert len(rows)==3
    assert all(r["status"]=="blocked" and r["request"] is None and r["run"] is None for r in rows)


def test_hold_command_uses_achieved_velocity():
    report=json.loads(study.ARCHIVE.read_bytes())
    for name,case in report["cases"].items():
        arm=study.prep.task.wall.parent.bc._changed_forearm_length(study.prep.task.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        arm=study.prep.task.wall.section_arm(arm,(40,80,3.5))
        state=case["hold"]["start"]
        q,v,ref=(np.array(state[k]) for k in ("q_rad","qd_rad_s","reference_q_rad"))
        assert max(abs(v))>0
        expected=study.physics.loaded.payload.torque(arm,q,v,36*(ref-q)-12*v,report["payload_kg"])
        np.testing.assert_allclose(state["command"]["requested_nm"],expected,rtol=0,atol=1e-12)
