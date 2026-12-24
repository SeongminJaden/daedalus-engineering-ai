import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_site_fold_shelf_transfer as study


def test_registered_goal_and_matched_references():
    r=json.loads(study.ARCHIVE.read_bytes())
    assert hashlib.sha256(study.TASK_FILE.read_bytes()).hexdigest()==r["task_file_sha256"]
    original=json.loads(study.SOURCE.read_bytes())
    assert hashlib.sha256(study.SOURCE.read_bytes()).hexdigest()==r["source_sha256"]
    assert (r["task"],r["split"],r["site_index"])==("shelf_lift","held_out",0)
    assert r["goal_m"]==list(dict((n,points) for n,split,points in study.registry.FAMILIES)["shelf_lift"][0])
    assert r["goal_m"]!=original["goal_m"] and r["target_id"]!=r["original_target_id"]
    assert r["periods"]==original["periods"]==[36,60] and r["deadline_s"]==3.
    assert r["design_sha256"]==original["design_sha256"] and r["start_q_rad"]==original["knots"][0]
    assert r["ik"]["position_status"]=="reached" and r["ik"]["within_joint_limits"]
    direct,fold=r["runs"]
    assert direct["knots"][::2]==fold["knots"][::2]==[r["start_q_rad"],r["ik"]["retarget_q_rad"]]
    expected=np.array(r["start_q_rad"])*.625+np.array(r["ik"]["retarget_q_rad"])*.375
    np.testing.assert_allclose(direct["knots"][1],expected,atol=1e-15)
    np.testing.assert_allclose(np.subtract(fold["knots"][1],expected),[0,0,0,0,-1,0],atol=1e-15)


def test_achieved_beam_and_stock_witnesses():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    measure=short.schedule.stock_evaluator(arm)
    beam=short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    for c in r["runs"]:
        trace=c["run"]["trace"]
        assert trace[0]["q_rad"]==r["start_q_rad"] and trace[0]["qd_rad_s"]==[0.]*6
        assert len(c["stock"])==len(trace)
        assert math.dist(forward_kinematics(arm,trace[-1]["q_rad"]).tool_position(),r["goal_m"])==pytest.approx(trace[-1]["task_error_m"],abs=1e-14)
        w=c["metrics"]["peaks"]["stress_pa"]
        i=w["tick"]
        q,v=map(np.asarray,(trace[i]["q_rad"],trace[i]["qd_rad_s"]))
        tau=np.asarray(trace[i-int(w["side"]=="left")]["command"]["applied_nm"])
        a=short.loaded.solve(arm,q,v,tau,2700.)
        check=beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)
        assert check["peak_stress_pa"]==pytest.approx(w["stress_pa"],abs=1e-8)
        worst=min(c["stock"],key=lambda s:s["min_gap_mm"])
        pairs=measure(trace[worst["tick"]])["pairs"]
        assert short.loaded.digest(pairs)==worst["pairs_sha256"]
        assert c["passes"]==all(v is True for v in c["checks"].values())
