import json
import math
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_indicator_return_attribution as study
    import hashlib
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-indicator-return-attribution-v1.json"
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="598f362afd21293b4060cc5e84a39569565fb891ded1b0656c5c3a3ba837f9f6"
    return json.loads(raw)


def test_achieved_peak_and_gravity_counterfactual(report):
    from projects.manipulator import embodiment_indicator_return_attribution as study
    old=study.io.pinned(study.SOURCE)["run"]
    d=report["diagnosis"]
    witness=max(old["beam"],key=lambda r:r["stress_pa"])
    assert witness==d["peak"] and d["static_peak_pa"]==max(r["stress_pa"] for r in d["static"])
    assert d["same_pose_static_pa"]==d["static"][witness["tick"]]["stress_pa"]
    cmd=old["trace"][witness["tick"]-int(witness["side"]=="incoming")]["command"]
    assert d["applied_nm"]==cmd["applied_nm"]
    assert d["dynamic_minus_stationary_pa"]==pytest.approx(witness["stress_pa"]-d["same_pose_static_pa"])
    assert d["attempt_retime"]==(d["static_peak_pa"]<=92000<witness["stress_pa"])


def test_retime_keeps_endpoints_and_actual_duty(report):
    from projects.manipulator import embodiment_indicator_return_attribution as study
    old=study.io.pinned(study.SOURCE)["protocol"]
    p=report["protocol"]
    assert p["ticks"]==48 and p["start"]==old["start"] and p["target"]==old["target"]
    assert report["protocol_sha256"]==study.io.digest(p)
    if not report["diagnosis"]["attempt_retime"]:
        assert report["run"] is report["assessment"] is None
        return
    trace=report["run"]["trace"]
    a=report["assessment"]
    assert study.one.prior.state(trace[0])==p["start"]
    assert a["exact_next_start"]==(study.one.prior.state(trace[-1])==p["target"])
    assert math.sqrt(sum(r["command"]["applied_nm"][1]**2 for r in trace[:-1])/48)==pytest.approx(a["shoulder_rms_nm"])
    assert a["archived_relay_reusable"]==(all(a["checks"].values()) and a["exact_next_start"])
