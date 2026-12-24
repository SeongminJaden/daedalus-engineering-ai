import hashlib
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_detour_morphology_transfer as study

ARCHIVE=study.archive.SOURCE_PATH.with_name("embodiment-detour-morphology-transfer-v1.json")


def test_reference_equality_continuity_and_censoring():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="2cef00a0274aabfbd2eed1efd2d3b741db21fc203ab4a67bf2a6554456bb35d6"
    r=json.loads(raw)
    first=json.loads(study.release.hold.residual.SOURCE_PATH.read_bytes())["rows"][0]["run"]
    start=r["nominal_runs"][0]["trace"][0]
    assert all(start[k]==first["trace"][0][k] for k in ("q_rad","qd_rad_s"))
    for i,run in enumerate(r["nominal_runs"]):
        refs=[s["reference_q_rad"] for s in run["trace"]]
        assert study.replay.ticks.parent.digest(refs)==r["references_sha256"][i]
        if i:
            last=r["nominal_runs"][i-1]["trace"][-1]
            assert all(run["trace"][0][k]==last[k] for k in ("q_rad","qd_rad_s"))
    if not all(r["nominal_release"].values()):
        assert len(r["nominal_runs"])==2 and r["nominal_second_stock"] is None
        assert not r["nominal_pass"] and r["nominal_second_status"]=="blocked_by_release_gate"


def test_actual_model_fk_torque_and_geometry():
    r=json.loads(ARCHIVE.read_bytes())
    stock=study.replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),0.)
    arm.link("base_column").genome.section.outer_height_m=.15
    assert study.replay.ticks.parent.digest(arm.model_dump(mode="json"))==r["design_sha256"]["nominal"]
    end=r["nominal_runs"][1]["trace"][-1]
    assert math.dist(forward_kinematics(arm,end["q_rad"]).tool_position(),r["goals_m"][0])==end["task_error_m"]
    start=r["nominal_runs"][1]["trace"][0]
    q,v=map(np.array,(start["q_rad"],start["qd_rad_s"]))
    torque=inverse_dynamics(arm,q,v,36*(np.array(start["reference_q_rad"])-q)-12*v,2700.)
    np.testing.assert_allclose(torque,start["command"]["requested_nm"],atol=1e-13)
    assert len(r["nominal_hold_stock"])==9
    assert all(len(s["pairs"])==10 for s in r["nominal_hold_stock"])
