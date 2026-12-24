import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_detour_loaded_retime as study

ARCHIVE = study.SOURCE.with_name("embodiment-detour-loaded-retime-v1.json")


def test_sources_starts_and_clock():
    raw = study.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == study.SHA
    base, result = json.loads(raw),json.loads(ARCHIVE.read_bytes())
    for k in ("policy_sha256","design_sha256","payload_kg","protocol","goals_m","reference_sha256","tcp_offset_m"):
        assert result[k] == base[k]
    assert result["source_sha256"] == study.SHA
    assert result["old_metrics"] == [s["metrics"] for s in base["stages"]]
    assert result["periods"] == [[24,36,60],[8],[20]]
    assert result["deadlines_s"] == [3.75,4.,4.625]
    previous = base["stages"][0]["run"]["trace"][0]
    states = {}
    for s in result["stages"]:
        trace = s["run"]["trace"]
        assert all(trace[0][k]==previous[k] for k in ("q_rad","qd_rad_s"))
        previous = trace[-1]
        states.update({s["start_s"]+r["time_s"]:r["q_rad"] for r in trace})
    for t,w in zip(base["deadlines_s"],result["old_deadline_observations"],strict=True):
        assert w["time_s"] == t
        xyz = forward_kinematics(study.loaded.assembly(),states[t]).tool_position()
        assert w["error_m"] == pytest.approx(math.dist(xyz,result["goals_m"][w["goal_index"]]),abs=1e-14)


def test_scaled_quintic_derivatives_and_loaded_command():
    p = json.loads(ARCHIVE.read_bytes())
    refs = json.loads(study.loaded.combined.source.SOURCE_PATH.read_bytes())["first_reference"]
    # A shared normalized position inside the second quintic.
    q0,q1 = map(np.array,refs[1:3])
    u = 1/3
    duration = 36/32
    f = 10*u**3-15*u**4+6*u**5
    fv = (30*u**2-60*u**3+30*u**4)/duration
    fa = (60*u-180*u**2+120*u**3)/duration**2
    row = p["stages"][0]["run"]["trace"][24+12]
    qr = q0+(q1-q0)*f
    np.testing.assert_allclose(row["reference_q_rad"],qr,atol=1e-14)
    q,v = map(np.array,(row["q_rad"],row["qd_rad_s"]))
    a = (q1-q0)*fa+36*(qr-q)+12*((q1-q0)*fv-v)
    tau = study.loaded.payload.torque(study.loaded.assembly(),q,v,a,.125)
    np.testing.assert_allclose(tau,row["command"]["requested_nm"],atol=1e-11)


def test_release_stock_and_structural_witness():
    r = json.loads(ARCHIVE.read_bytes())
    assert r["old_eligible"] is False
    for s in r["stages"]:
        assert all(len(row["pairs"])==10 for row in s["stock"])
        trace = s["run"]["trace"]
        cmds = [row["command"] for row in trace if row["command"]]
        assert sum(bool(c["clipped_joints"]) for c in cmds) == s["metrics"]["clips"]
        assert len(s["beam"]["samples"]) == 2*len(cmds)
    s = r["stages"][0]
    w = s["beam"]["peaks"]["stress_pa"]
    trace = s["run"]["trace"]
    state = trace[w["tick"]]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    tau = np.array(trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"])
    arm = study.loaded.assembly()
    a = study.loaded.solve(arm,q,v,tau,2700.)
    beam = study.loaded.replay.SCHEDULE.parent.beam.beam
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    out = beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)
    assert out["peak_stress_pa"] == pytest.approx(w["stress_pa"],abs=1e-8)
    assert (r["second_leg_status"]=="executed") == all(r["release_checks"].values())
    eligible = (len(r["stages"])==3 and r["stages"][-1]["run"]["goal_pass"] and all(
        s["run"]["completed"] and not s["metrics"]["clips"] and all(s["beam"]["checks"][k] for k in ("stress_pa","displacement_m"))
        and all(p["status"]=="positive_gap" for row in s["stock"] for p in row["pairs"]) for s in r["stages"]))
    assert r["route_eligible"] == eligible
    failures = [(s["stage"],t["hold_tick"],p["pair"],p["status"]) for s in r["stages"]
                for t in s["stock"] for p in t["pairs"] if p["status"]!="positive_gap"]
    assert failures == [("first",18,["base_column","forearm"],"positive_material_overlap")]
