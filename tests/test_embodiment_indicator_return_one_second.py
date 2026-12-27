import json
import math
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_indicator_return_one_second as study
    import hashlib
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-indicator-return-one-second-v1.json"
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="dd27823f1ca468df6cda7eae905825c6840a66eaee290af9507c4a4de405cf37"
    return json.loads(raw)


def test_retimed_reference_carries_start_and_observes_both_deadlines(report):
    from projects.manipulator import embodiment_indicator_return_one_second as study
    old=study.io.pinned(study.CONTROL)
    q=report["protocol"]
    assert q["ticks"]==4*old["protocol"]["ticks"]
    assert study.io.digest(q)==report["protocol_sha256"]
    assert all(q[k]==old["protocol"][k] for k in ("identity","start","target","caps","limits","peak_cap_nm"))
    trace=report["run"]["trace"]
    assert study.prior.state(trace[0])==q["start"]
    for past,current in zip(old["run"]["trace"],trace[::4],strict=True):
        assert past["reference_q_rad"]==pytest.approx(current["reference_q_rad"],abs=1e-14)
    assert report["old_deadline_error_m"]==trace[8]["error_m"]
    assert report["assessment"]["exact_next_start"]==(study.prior.state(trace[-1])==q["target"])


def test_actual_shoulder_duty_and_batch_time(report):
    from projects.manipulator import embodiment_indicator_return_one_second as study
    old=study.io.pinned(study.CONTROL)
    q=report["protocol"]
    assert q["revised_batch_s"]==12.
    r=report["run"]
    squares=[s["command"]["applied_nm"][1]**2 for s in r["trace"][:-1]]
    assert math.sqrt(math.fsum(squares)/32)==pytest.approx(report["assessment"]["shoulder_rms_nm"])
    assert report["assessment"]["remaining_integral_nm2_s"]==pytest.approx(
        old["protocol"]["available_integral_nm2_s"]+.75*3.5**2-math.fsum(squares)/32)
