import math
import pytest
from projects.manipulator import embodiment_shoulder_duty_budget as study


def test_fixture_boundaries_and_unobserved_returns():
    report=study.audit()
    for row in report["rows"]:
        r=row["reports"]
        assert r["1_visits_3.50Nm"]["status"]=="observed_within_budget"
        q=r["4_visits_3.50Nm"]
        assert q["status"]=="unknown_return_motion" and len(q["missing_returns"])==3
        assert len(set(q["phase_trace_sha256"]))==4 and len(q["phase_trace_sha256"])==6
        assert q["known_s"]==10.5 and q["total_s"]==11.25
        total=q["known_integral_nm2_s"]+.75*q["max_aggregate_return_rms_nm"]**2
        assert math.sqrt(total/q["total_s"])==pytest.approx(3.50)
        assert r["4_visits_3.30Nm"]["rms_lower_nm"]>3.30 and r["4_visits_3.30Nm"]["status"]=="budget_infeasible"


def test_no_zero_cost_resets_or_unlimited_return_peaks():
    def phase(start,end):
        return dict(start=start,end=end,duration_s=1.,peak_nm=2.,integral_nm2_s=4.,trace_sha256=str(start))
    phases=[phase("a","b"),phase("b","c")]
    tasks={"x":phase("c","d")}
    assert study.budget(phases,tasks,["x","x"],1.,100.,3.)["max_aggregate_return_rms_nm"]==3.
    assert study.budget(phases,tasks,["x"],1.,2.,2.)["status"]=="observed_within_budget"
    with pytest.raises(ValueError,match="release"):
        study.budget(phases,{"x":phase("wrong","d")},["x"],1.,2.,2.)


def test_pinned_duty_archive():
    import hashlib
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-shoulder-duty-budget-v1.json"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "48e7d65deee6629c4481d14c2d77a8af4477e8a792b6f330642a44cae4c3394c"
    assert study.io.choice.encoded(study.audit()).encode() == raw
