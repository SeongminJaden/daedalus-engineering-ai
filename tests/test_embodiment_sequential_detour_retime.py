import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_sequential_detour_retime as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-detour-retime-v1.json")


def test_frozen_route_and_deadlines():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="87a2b1ec4f6519bb5a305aafa8df03aed48ee6c479fb30705c423009fe3694e1"
    result=json.loads(raw)
    prior=study.prior.DYNAMICS.paired.bundle.pinned(study.SOURCE_PATH,study.SOURCE_SHA)
    assert result["identities"]==prior["identities"]
    for old,new in zip(prior["rows"],result["rows"],strict=True):
        for field in ("reference_knots","goal_m","frozen_policy_command","frozen_policy_request"):
            assert old[field]==new[field]
    first,second=result["rows"]
    assert first["periods"]==[8,12,20] and second["periods"]==[20]
    assert [first["original_deadline_s"],first["relaxed_deadline_s"],second["relaxed_deadline_s"]]==[.625,1.25,1.875]
    for i,tick in enumerate((0,8,20,40)):
        np.testing.assert_allclose(first["run"]["trace"][tick]["reference_q_rad"],first["reference_knots"][i],atol=1e-14)
    assert result["first_goal_error_at_original_deadline_m"]==first["run"]["trace"][20]["task_error_m"]
    if first["status"]!="pass":
        assert second["status"]=="blocked_by_prior_waypoint" and second["run"] is None


def test_terminal_error_torque_caps_and_cad_link():
    r=json.loads(ARCHIVE.read_bytes())
    arm=study.prior.ticks.parent.stock._changed_forearm_length(study.prior.ticks.parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    trace=r["rows"][0]["run"]["trace"]
    for step in (20,40):
        q=trace[step]["q_rad"]
        true_error=math.dist(forward_kinematics(arm,q).tool_position(),r["rows"][0]["goal_m"])
        assert trace[step]["task_error_m"]==pytest.approx(true_error)
        assert study.prior.ticks.parent.digest([r["identities"]["plant"],q])==r["achieved_stock"][step]["state_id"]
    clips=0
    for s in trace[:-1]:
        c=s["command"]
        np.testing.assert_array_equal(np.clip(c["requested_nm"],-4,4),c["applied_nm"])
        clips+=bool(c["clipped_joints"])
    assert r["rows"][0]["run"]["clipped_commands"]==clips
    assert all(len(c["pairs"])==10 for c in r["achieved_stock"])
