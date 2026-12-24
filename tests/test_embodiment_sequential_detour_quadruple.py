import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_sequential_detour_quadruple as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-detour-quadruple-v1.json")


def test_clocks_and_policy_identity():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="cbef4a18f91c448bd66fccb387da539e0fba15f2dd5cb26194925802a2f623e4"
    r=json.loads(raw)
    base=study.parent.prior.DYNAMICS.paired.bundle.pinned(study.parent.SOURCE_PATH,study.parent.SOURCE_SHA)
    for old,new in zip(base["rows"],r["rows"],strict=True):
        assert all(old[k]==new[k] for k in ("reference_knots","goal_m","frozen_policy_request","frozen_policy_command"))
    first,second=r["rows"]
    assert first["deadlines_s"]==[.625,1.25,2.5] and second["deadlines_s"]==[1.25,1.875,3.125]
    trace=first["run"]["trace"]
    assert [c["error_m"] for c in r["first_goal_clock_checks"]]==[trace[i]["task_error_m"] for i in (20,40,80)]
    for i,t in enumerate((0,16,40,80)):
        np.testing.assert_allclose(trace[t]["reference_q_rad"],first["reference_knots"][i],atol=1e-14)
    if first["status"]=="pass":
        assert second["run"]["trace"][0]["q_rad"]==trace[-1]["q_rad"]
        assert second["run"]["trace"][0]["qd_rad_s"]==trace[-1]["qd_rad_s"]
    else:
        assert second["status"]=="blocked_by_prior_waypoint" and second["run"] is None


def test_achieved_cad_and_fk_witness():
    r=json.loads(ARCHIVE.read_bytes())
    stock=study.parent.prior.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    trace=r["rows"][0]["run"]["trace"]
    for row in r["rows"][1:]:
        if row["run"]:
            trace=trace+row["run"]["trace"][1:]
    for s,pose in zip(trace,r["achieved_stock"],strict=True):
        assert pose["state_id"]==study.parent.prior.ticks.parent.digest([r["identities"]["plant"],s["q_rad"]])
        assert len(pose["pairs"])==10
    tick=min(range(len(trace)),key=lambda i:min(p["distance_mm"] for p in r["achieved_stock"][i]["pairs"]))
    poses=stock.geometry.contacts(arm,trace[tick]["q_rad"],stock.geometry.cad.require_kernel())
    assert [p for p in poses if not p["adjacent"]]==r["achieved_stock"][tick]["pairs"]
    first=r["rows"][0]
    xyz=forward_kinematics(arm,trace[80]["q_rad"]).tool_position()
    np.testing.assert_allclose(np.linalg.norm(xyz-first["goal_m"]),first["run"]["terminal_task_error_m"],atol=1e-14)
