import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from projects.manipulator import embodiment_detour_short_loaded as study

ARCHIVE=study.gravity.SOURCE.with_name("embodiment-detour-short-loaded-v1.json")


def test_donor_ancestry_and_fk_against_cartesian_command():
    result=json.loads(ARCHIVE.read_bytes())
    arm,nominal,donor,endpoints=study.sources()
    assert result["reference_sha256"]!=nominal["reference_sha256"]
    assert result["design_sha256"]!=nominal["design_sha256"]
    assert result["design_sha256"]==study.loaded.digest(arm.model_dump(mode="json"))
    assert arm.link("forearm").length_m==pytest.approx(study.loaded.assembly().link("forearm").length_m-.02)
    assert arm.link("forearm").genome.section.wall_thickness_m==.0045
    assert result["nominal_source_sha256"]==hashlib.sha256(study.gravity.SOURCE.read_bytes()).hexdigest()
    for check,row,goal in zip(endpoints,donor["rows"],nominal["goals_m"],strict=True):
        assert row["goal_m"]==goal
        xyz=forward_kinematics(arm,row["reference_knots"][-1]).tool_position()
        assert math.dist(xyz,row["frozen_policy_command"]["command_m"])==pytest.approx(check["command_error_m"],abs=1e-14)
        assert check["command_error_m"]<6e-6


def test_common_start_clock_and_loaded_elbow_witness():
    r=json.loads(ARCHIVE.read_bytes())
    arm,nominal,_,_=study.sources()
    previous=nominal["stages"][0]["run"]["trace"][0]
    for s in r["stages"]:
        trace=s["run"]["trace"]
        assert all(trace[0][k]==previous[k] for k in ("q_rad","qd_rad_s"))
        previous=trace[-1]
    assert r["periods"]==nominal["periods"]==[[24,36,60],[8],[20]]
    first=r["stages"][0]
    trace=first["run"]["trace"]
    req=trace[0]["command"]["requested_nm"]
    np.testing.assert_allclose(req,joint_torques(arm,trace[0]["q_rad"],2700.,tip_force_n=.125*gravity_vector()),atol=1e-10)
    w=first["beam"]["peaks"]["stress_pa"]
    q,v=map(np.array,(trace[w["tick"]]["q_rad"],trace[w["tick"]]["qd_rad_s"]))
    tau=np.asarray(trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"])
    acc=study.loaded.solve(arm,q,v,tau,2700.)
    np.testing.assert_allclose(study.loaded.payload.torque(arm,q,v,acc,.125),tau,atol=1e-9)
    beam=study.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    witness=beam.response(arm,beam.section(arm),(q,v,acc),.125,tau,elbow)
    assert witness["peak_stress_pa"]==pytest.approx(w["stress_pa"],abs=1e-8)


def test_release_and_independent_route_verdict():
    r=json.loads(ARCHIVE.read_bytes())
    assert not r["nominal_eligible"]
    hold=next(s for s in r["stages"] if s["stage"]=="hold")
    assert bool(all(r["release_checks"].values()))==(r["second_leg_status"]=="executed")
    assert r["release_checks"]["tracking"]==(hold["run"]["terminal_task_error_m"]<=.001)
    for s in r["stages"]:
        assert all(len(t["pairs"])==10 for t in s["stock"])
    eligible=(len(r["stages"])==3 and r["stages"][-1]["metrics"]["error_m"]<=.001 and all(
        s["run"]["completed"] and not s["metrics"]["clips"] and s["metrics"]["peaks"]["stress_pa"]["stress_pa"]<=1e5
        and s["metrics"]["peaks"]["displacement_m"]["displacement_m"]<=.5e-6
        and all(p["status"]=="positive_gap" for t in s["stock"] for p in t["pairs"]) for s in r["stages"]))
    assert r["route_eligible"]==eligible
