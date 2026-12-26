import copy
import json
import math
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_indicator_return_trial as study
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-indicator-return-trial-v1.json"
    import hashlib
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="8bb1d87658b91008e1857f5d87bf473f881178f1f6e9f8002625ebd4a2dceae5"
    return json.loads(raw)


def test_continuity_and_independent_torque_witness(report):
    from projects.manipulator import embodiment_indicator_return_trial as study
    p,r,a=report["protocol"],report["run"],report["assessment"]
    assert study.io.digest(p)==report["protocol_sha256"]
    assert study.state(r["trace"][0])==p["start"] and p["start"]["qd_rad_s"]!=[0.]*6
    assert len(r["trace"])==9 and r["trace"][-1]["time_s"]==.25
    tau=[row["command"]["applied_nm"][1] for row in r["trace"][:-1]]
    assert max(map(abs,tau))==a["shoulder_peak_nm"]==4.0
    assert math.sqrt(sum(t*t for t in tau)/8)==pytest.approx(a["shoulder_rms_nm"])
    assert a["checks"]["stock"] and not a["checks"]["tracking"] and not a["checks"]["stress_cap"]
    assert a["max_state_errors"]["reference_q_rad"]==0 and a["max_state_errors"]["q_rad"]>0
    assert not a["archived_relay_reusable"]


def test_changed_start_refused(report):
    from projects.manipulator import embodiment_indicator_return_trial as study
    p=report["protocol"]
    alternate=copy.deepcopy(p["start"])
    alternate["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError,match="incoming state"):
        study.assess(report["run"],alternate,p["target"],p)


def test_assessment_reconstructs_from_trace(report):
    from projects.manipulator import embodiment_indicator_return_trial as study

    p = report["protocol"]
    assert study.assess(report["run"], p["start"], p["target"], p) == report["assessment"]
