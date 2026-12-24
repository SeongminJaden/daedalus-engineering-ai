import json

import numpy as np
import pytest
from physics.dynamics.equations import inverse_dynamics
from physics.dynamics.forward import forward_dynamics
from projects.manipulator import embodiment_demo_handoff_reference_feedback as study

prior = study.demand.contract.grid.repair.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-reference-feedback-v1.json"


def test_clock_reference_and_initial_commands():
    data = json.loads(ARCHIVE.read_bytes())
    source = prior.load(*study.SOURCE)
    for name,branch in data["branches"].items():
        refs = source["branches"][name]["rows"]
        assert branch["reference_sha256"]==prior.sim._digest(refs)
        a,b = branch["runs"]
        assert a["rows"][0]==b["rows"][0]
        assert a["rows"][1]["qd_rad_s"]!=b["rows"][1]["qd_rad_s"]
        for r in (a,b):
            assert r["failure"] is None
            assert [s["time_s"] for s in r["rows"]]==[s["time_s"] for s in refs]
            assert r["rows"][-1]["command"] is None
            assert r["clipped_commands"]==sum(s["command"]["clipped"] for s in r["rows"][:-1])


def test_independent_frozen_controller_and_first_interval():
    data = json.loads(ARCHIVE.read_bytes())
    source = prior.load(*study.SOURCE)
    controller = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
    for name,b in data["branches"].items():
        refs = source["branches"][name]["rows"]
        for height,r in zip((90,150),b["runs"],strict=True):
            arm = controller.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m = height/1000
            for i in (0,10,20):
                row = r["rows"][i]
                q,v = np.array(row["q_rad"]),np.array(row["qd_rad_s"])
                ref = refs[i]
                a = ref["qdd_rad_s2"]+36*(ref["q_rad"]-q)+12*(ref["qd_rad_s"]-v)
                tau = inverse_dynamics(controller,q,v,a,2700.)
                np.testing.assert_allclose(tau,row["command"]["requested_nm"],rtol=0,atol=1e-12)
                if i==0:
                    h = 1/400
                    applied = np.clip(tau,-10,10)
                    for _ in range(20):
                        vm = v+h/2*forward_dynamics(arm,q,v,applied,2700.)
                        am = forward_dynamics(arm,q+h/2*v,vm,applied,2700.)
                        q,v = q+h*vm,v+h*am
                    np.testing.assert_allclose(q,r["rows"][1]["q_rad"],atol=1e-13,rtol=0)


def test_reported_error_and_peak():
    data = json.loads(ARCHIVE.read_bytes())
    for b in data["branches"].values():
        for height,r in zip((90,150),b["runs"],strict=True):
            arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
            arm.link("base_column").genome.section.outer_height_m = height/1000
            errors = [np.linalg.norm(prior.sim.forward_kinematics(arm,s["q_rad"]).tool_position()-s["goal_m"]) for s in r["rows"]]
            assert r["terminal_task_error_m"]==pytest.approx(errors[-1])
            assert r["peak_task_error_m"]==pytest.approx(max(errors))
