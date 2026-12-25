import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_arch_wall_commissioning as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_same_rest_and_preparation_reference(report):
    saved = study.PATH.with_name("embodiment-radial-arch-wall-commissioning-v1.json")
    assert saved.read_bytes() == (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    src=json.loads(study.settled.prep.ARCHIVE.read_bytes())["cases"]["short"]
    control,=[r for r in src["runs"] if r["ticks"]==64]
    assert report["initial_rest_rad"]==src["start_q_rad"] and report["target_q_rad"]==src["target_q_rad"]
    assert report["movement"]["reference_sha256"]==control["reference_sha256"]
    assert len(report["static_samples"])==17 and all(s["pair_count"]==10 for s in report["static_samples"])
    for k in study.transfer.STATE:
        assert report["movement"]["initial"][k]==control["initial"][k]
        assert report["hold"]["start"][k]==report["movement"]["terminal"][k]


def test_release_from_actual_state_and_first_policy_input(report):
    prior=json.loads(study.PATH.read_bytes())
    q=report["hold"]["terminal"]["q_rad"]
    v=report["hold"]["terminal"]["qd_rad_s"]
    assert report["hold"]["checks"]["terminal_joint"]==(max(abs(x-y) for x,y in zip(q,report["target_q_rad"]))<=report["hold_joint_limit_rad"])
    assert report["hold"]["checks"]["terminal_speed"]==(max(map(abs,v))<=report["hold_speed_limit_rad_s"])
    assert q!=prior["handoff"]["q_rad"]
    if report["achieved_handoff"]:
        arm=study.source.transfer.wall.section_arm(study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02),(40,80,4))
        xyz=forward_kinematics(arm,q).tool_position().tolist()
        assert report["sites"][0]["request"]["tool_xyz"]==xyz
        assert xyz!=report["prescribed_comparator_first_request"]["tool_xyz"]
        for row in report["sites"]:
            if row["run"]:
                tcp=forward_kinematics(arm,row["run"]["terminal"]["q_rad"]).tool_position()
                assert math.dist(tcp,row["goal_m"])==pytest.approx(row["run"]["metrics"]["error_m"],abs=1e-13)


def test_failed_static_screen_blocks_movement_and_policy(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Unexpected successor execution")
    monkeypatch.setattr(study.transfer.sections,"evaluate",lambda *a:[dict(checks=dict(stock=False))])
    monkeypatch.setattr(study.settled.prep,"run",forbidden)
    monkeypatch.setattr(study.source,"execute",forbidden)
    d=study.audit()
    assert d["block_reason"]=="static_preparation_failed" and d["achieved_handoff"] is None
    assert d["movement"] is d["hold"] is None
    assert all(s["status"]=="blocked" and s["request"] is s["run"] is None for s in d["sites"])
