import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_clone_first_leg as study


def test_pinned_comparison_and_planner():
    r=json.loads(study.ARCHIVE.read_bytes())
    for filename,digest in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/filename).read_bytes()).hexdigest()==digest
    parent=json.loads(study.handoff.SOURCE.read_bytes())
    fold,=[a for a in parent["runs"] if a["name"]=="fold"]
    p=json.loads(study.source.ARCHIVE.read_bytes())
    trial=r["trial"]
    assert p["rotated"]==r["decision"] and p["model_sha256"]==r["policy_sha256"]
    assert r["control"]["metrics"]==fold["metrics"]
    assert trial["start"]["q_rad"]==fold["run"]["trace"][0]["q_rad"]
    assert trial["start"]["qd_rad_s"]==fold["run"]["trace"][0]["qd_rad_s"]
    a,b,c=np.array(trial["knots"])
    offset=b-(a+3/8*(c-a))
    np.testing.assert_allclose(offset,[0,0,0,0,-1,0],atol=1e-15)
    assert trial["final"]["tick"]==96 and r["further_sites_queried"]==0


def test_independent_fk_and_limits():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.first.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    t=r["trial"]
    command=r["decision"]["command_target_xyz_m"]
    tip=forward_kinematics(arm,t["final"]["q_rad"]).tool_position()
    assert math.dist(tip,command)==pytest.approx(t["achieved_to_command_m"],abs=1e-14)
    assert math.dist(tip,r["goal_m"])==pytest.approx(t["achieved_to_goal_m"],abs=1e-14)
    assert math.dist(forward_kinematics(arm,t["knots"][-1]).tool_position(),command)==pytest.approx(t["ik"]["retarget_error_m"])
    m=t["metrics"]
    expected=(m["error_m"]<=.001 and m["peak_requested_nm"]<=4 and m["clips"]==0 and m["stop"] is None
              and m["peaks"]["stress_pa"]["stress_pa"]<=100000 and m["peaks"]["displacement_m"]["displacement_m"]<=.5e-6
              and t["stock"]["count"]==970 and t["stock"]["minimum_mm"]>0 and not t["stock"]["failures"])
    assert t["passes"]==expected


def test_abstention_or_inconsistent_command_never_plans():
    assert study.execute(None,None,{"status":"abstained_outside_hull","command_target_xyz_m":None})["run"] is None
    with pytest.raises(ValueError,match="Inconsistent"):
        study.execute(None,None,{"status":"issued","command_target_xyz_m":None})
