import numpy as np
import json
import os
from pathlib import Path

from projects.manipulator import embodiment_grating_spring_retime as study


def test_retiming_preserves_path_and_scales_reference_derivatives():
    ref = study.cap.loaded.loaded.reference
    knots = [[.1,-.3],[.5,.2]]
    for tick in (0,16,32,48,64):
        q,v,a = ref(knots,[64],tick)
        q2,v2,a2 = ref(knots,[80],tick*5//4)
        np.testing.assert_allclose(q2,q)
        np.testing.assert_allclose(v2,v*.8)
        np.testing.assert_allclose(a2,a*.8**2)


def test_achieved_state_and_deadline_evidence():
    path = os.environ.get("GRATING_SPRING_RETIME_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    old = study.io.pinned(study.SOURCE)
    assert (report["new_ticks"],report["rates_hz"]) == (80,[32,256])
    for case,baseline in zip(report["cases"],old["cases"], strict=True):
        run,prior = case["run"],baseline["run"]
        trace = run["trace"]
        assert study.io.digest(trace) == run["trace_sha256"]
        assert case["donor"] == baseline["donor"]
        assert case["baseline_trace_sha256"] == prior["trace_sha256"]
        assert trace[0] == prior["trace"][0]
        if run["checks"]["completed"]:
            assert len(trace) == 81 and trace[-1]["time_s"] == 2.5
            assert trace[-1]["reference_q_rad"] == prior["trace"][-1]["reference_q_rad"]
            assert case["old_deadline_error_m"] == trace[64]["error_m"]
            assert trace[64]["reference_q_rad"] != trace[80]["reference_q_rad"]
        peak = max(abs(x) for r in trace if r["command"] for x in r["command"]["requested_nm"])
        assert run["checks"]["requested"] == (peak <= report["caps"]["requested_torque_nm"])
        assert run["passed"] == all(run["checks"].values())
