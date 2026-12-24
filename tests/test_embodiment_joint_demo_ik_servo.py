import hashlib
import json
import numpy as np
import pytest
from physics.dynamics.equations import inverse_dynamics
from physics.dynamics.forward import forward_dynamics
from projects.manipulator import embodiment_joint_demo_ik_servo as sim


@pytest.fixture(scope="module")
def report():
    return sim.study()


def test_matched_starts_and_preserved_controls(report):
    for c in report["cases"]:
        copied, ik = c["copied"], c["ik"]
        assert copied["initial"] == ik["initial"]
        assert copied["rows"][0]["achieved"] == ik["rows"][0]["achieved"]
        assert copied["initial"]["qd_rad_s"] == [0.]*6
        assert c["copied_parity_sha256"] == sim.COPIED_SHA[c["design"]]
        assert [r["goal_id"] for r in copied["rows"]] == [r["goal_id"] for r in ik["rows"]]
        for branch in (copied,ik):
            last = branch["rows"][-1]
            assert last["status"] == "source_rejected" and last["rejected_joints"] == ["j3_elbow"]
            assert last["command"] is None and last["achieved"] is None
    short = report["cases"][0]["ik"]
    assert [r["status"] for r in short["rows"]] == ["no_reference"]+["blocked_suffix"]*3+["source_rejected"]
    assert short["assessed_knots"] == 1 and short["issued_commands"] == 0
    assert short["final_valid_goal_error_m"] is None and short["peak_applied_nm"] is None


def test_first_long_interval_independently_integrated(report):
    case = report["cases"][2]["ik"]
    first, second = case["rows"][:2]
    arm = sim.source._changed_forearm_length(sim.source.build_arm(), .02)
    q = np.array(first["achieved"]["q_rad"])
    v = np.zeros(6)
    ref = np.array(first["reference_q_rad"])
    assert np.linalg.norm(ref-q) > .43
    torque = np.clip(inverse_dynamics(arm, q, v, 36.*(ref-q), 2700.), -10., 10.)
    np.testing.assert_allclose(torque, first["command"]["applied_nm"], atol=1e-13)
    h = 1/400
    for _ in range(20):
        a = forward_dynamics(arm, q, v, torque, 2700.)
        mid_v = v + .5*h*a
        mid_a = forward_dynamics(arm, q+.5*h*v, mid_v, torque, 2700.)
        q, v = q+h*mid_v, v+h*mid_a
    np.testing.assert_allclose(q, second["achieved"]["q_rad"], rtol=0, atol=1e-13)
    np.testing.assert_allclose(v, second["achieved"]["qd_rad_s"], rtol=0, atol=1e-13)
    for c in report["cases"]:
        for mode in ("copied","ik"):
            assert all(r["beam"]["elbow_projection_error_nm"]<1e-8 for r in c[mode]["rows"] if r["beam"])


def test_plant_stop_blocks_future_scoring(monkeypatch):
    prior = sim.static.study()["cases"][1]
    monkeypatch.setattr(sim.servo, "midpoint_step", lambda *args: (np.full(6, 30.), np.zeros(6)))
    run = sim.run(sim.source.build_arm(), prior["rows"], "ik")
    assert run["termination"] == dict(reason="plant_stop", sample=0, substep=1)
    assert [r["status"] for r in run["rows"]][1:] == ["blocked_suffix"]*3+["source_rejected"]
    assert run["assessed_knots"] == 1 and run["final_valid_goal_error_m"] is None


def test_regenerated_report(report):
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest() == "d74c73aeecb2bb1f34b0dc87ac157f1def3271bb4b9d8ef3c6cc024408b8b02c"
