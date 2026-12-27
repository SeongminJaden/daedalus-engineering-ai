import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_grating_robust_feedback as study


def test_initial_compensation_sign_and_other_axes():
    sample = dict(assist_nm=-2., command=dict(requested_nm=[3.,4.,5.]))
    assert study.initial_request(sample,1,20,10) == [3.,6.,5.]
    assert sample["command"]["requested_nm"] == [3.,4.,5.]


def test_feedback_trace():
    path = os.environ.get("GRATING_ROBUST_FEEDBACK_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    control = study.io.pinned(study.previous.CONTROL)
    assert report["spring"]["active_turns"] == 23 and report["plant_factor"] == .95
    assert len(report["cases"]) == 2
    for case, base in zip(report["cases"],control["cases"],strict=True):
        run = case["run"]
        trace = run["trace"]
        assert case["donor"] == base["donor"]
        assert study.io.digest(trace) == run["trace_sha256"]
        assert trace[0]["command"]["requested_nm"] == pytest.approx(case["expected_initial_requested_nm"], abs=1e-12)
        assert trace[0]["controller_assist_nm"] == pytest.approx(base["run"]["trace"][0]["assist_nm"]*24/23)
        for row in trace:
            assert row["plant_assist_nm"] == pytest.approx(row["controller_assist_nm"]*.95)
            assert row["reference_q_rad"] == base["run"]["trace"][row["tick"]]["reference_q_rad"]
        commands = [r["command"] for r in trace if r["command"] is not None]
        peak = max(abs(x) for c in commands for x in c["requested_nm"])
        assert peak == run["peak_requested_nm"]
        assert run["checks"]["requested"] == (peak <= report["caps"]["requested_torque_nm"])
        assert run["passed"] == all(run["checks"].values())
