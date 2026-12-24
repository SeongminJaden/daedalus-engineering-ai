import json

import numpy as np
import pytest
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_clone_gain_tracking_beam as study


def fixture():
    arm = study.design.build_arm()
    q = np.zeros(6)
    v = np.zeros(6)
    applied = np.array([0., 3., 1., 0., .1, 0.])
    command = {"applied_nm": applied.tolist(), "requested_nm": [12.] * 6}
    return arm, dict(trace=[dict(q_rad=q, qd_rad_s=v, time_s=t, command=c)
                            for t, c in [(0., command), (1/32, None)]],
                     cap_nm=3., completed=True, goal_pass=True, stop=None,
                     clipped_commands=1, terminal_task_error_m=.0005)


def test_applied_torque_controls_acceleration_and_endpoint_side():
    arm, run = fixture()
    output = study.evaluate(arm, run, None, None)
    assert [(r["tick"], r["side"], r["torque_tick"]) for r in output["samples"]] == [(0,"right",0),(1,"left",0)]
    sample = output["samples"][0]
    torque = inverse_dynamics(arm, np.zeros(6), np.zeros(6), np.array(sample["acceleration_rad_s2"]), 2700.)
    np.testing.assert_allclose(torque, run["trace"][0]["command"]["applied_nm"], atol=1e-9)
    assert sample["elbow_projection_error_nm"] < 1e-8
    assert output["status"] == "unassessed"
    assert study.evaluate(arm, run, sample["stress_pa"], sample["displacement_m"])["status"] == "pass"
    assert study.evaluate(arm, run, sample["stress_pa"]*.99, sample["displacement_m"])["status"] == "fail"


def test_stopped_run_preserves_prefix_without_deadline_verdict():
    arm, run = fixture()
    run.update(completed=False, terminal_task_error_m=None, goal_pass=None, stop={"tick":0})
    run["trace"].pop()
    result = study.evaluate(arm, run, 1e5, 5e-7)
    assert result["status"] == "unassessed" and result["stop"] == run["stop"]
    assert len(result["samples"]) == 1 and result["checks"]["stress_pa"] is None


def test_source_hash_limit_and_abstention(tmp_path, monkeypatch):
    path = tmp_path / "source.json"
    path.write_text("{}")
    with pytest.raises(ValueError, match="hash"):
        study.study(path)
    with pytest.raises(ValueError, match="Limits"):
        study.study(path, -1)
    arm = study.design._changed_forearm_length(study.design.build_arm(), 0.)
    case = dict(design="nominal", design_sha256=study.design._digest(arm.model_dump(mode="json")),
                source_status="abstained", results=None)
    parent = dict.fromkeys(("source_sha256","policy_sha256","adapter_sha256","checkpoint_sha256",
                            "split","anchor","station","goal_m","goal_tolerance_m"))
    path.write_text(json.dumps(dict(parent, cases=[case])))
    monkeypatch.setattr(study, "SOURCE_SHA", study.hashlib.sha256(path.read_bytes()).hexdigest())
    assert study.study(path)["cases"] == [case]
