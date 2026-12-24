import json

import numpy as np
import pytest
from physics.dynamics.forward import forward_dynamics

from projects.manipulator import embodiment_demo_handoff_feedback_refinement as study

ARCHIVE = study.prior.gate.data/"embodiment-demo-handoff-feedback-refinement-v1.json"


def test_archived_baselines_and_controller_clock():
    data = json.loads(ARCHIVE.read_bytes())
    original = study.prior.load(*study.SOURCE)
    for name,b in data["branches"].items():
        assert b["reference_sha256"]==original["branches"][name]["reference_sha256"]
        for index,h in enumerate(("90","150")):
            base = original["branches"][name]["runs"][index]
            rates = b["by_height_mm"][h]
            assert rates["400"]==base
            for hz in ("800","1600"):
                r=rates[hz]
                assert r["rows"][0]==base["rows"][0] and r["plant_sha256"]==base["plant_sha256"]
                assert [(v["tick"],v["time_s"],v["goal_m"]) for v in r["rows"]]==[
                    (v["tick"],v["time_s"],v["goal_m"]) for v in base["rows"]]
                assert r["failure"] is None and r["clipped_commands"]==0


def test_independent_high_rate_interval():
    data = json.loads(ARCHIVE.read_bytes())
    r = data["branches"]["teacher"]["by_height_mm"]["150"]["1600"]["rows"]
    arm = study.prior.sim._changed_forearm_length(study.prior.sim.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    i=9
    q,v = np.array(r[i]["q_rad"]),np.array(r[i]["qd_rad_s"])
    tau = r[i]["command"]["applied_nm"]
    dt = 1/1600
    for _ in range(80):
        midq=q+.5*dt*v
        midv=v+.5*dt*forward_dynamics(arm,q,v,tau,2700.)
        q,v=q+dt*midv,v+dt*forward_dynamics(arm,midq,midv,tau,2700.)
    np.testing.assert_allclose(q,r[i+1]["q_rad"],rtol=0,atol=1e-13)
    np.testing.assert_allclose(v,r[i+1]["qd_rad_s"],rtol=0,atol=1e-13)


def test_paired_base_effect_and_grid_differences():
    data = json.loads(ARCHIVE.read_bytes())
    for b in data["branches"].values():
        for hz in ("400","800","1600"):
            runs = [b["by_height_mm"][h][hz] for h in ("90","150")]
            effect=b["base_effect_by_hz"][hz]
            assert effect["terminal_task_error_delta_m"] == pytest.approx(
                runs[1]["rows"][-1]["task_error_m"]-runs[0]["rows"][-1]["task_error_m"])
            tau = np.array([[r["command"]["applied_nm"] for r in run["rows"][:-1]] for run in runs])
            np.testing.assert_array_equal(np.max(abs(tau[1]-tau[0]),axis=0),effect["max_abs_applied_delta_by_joint_nm"])
        for h,diffs in b["refinement_by_height_mm"].items():
            runs = b["by_height_mm"][h]
            for d,(a,z) in zip(diffs,[("400","800"),("800","1600")],strict=True):
                assert d["terminal_task_error_delta_m"]==pytest.approx(runs[z]["terminal_task_error_m"]-runs[a]["terminal_task_error_m"])
