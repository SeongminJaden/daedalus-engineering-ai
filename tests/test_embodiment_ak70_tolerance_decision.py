import math
import pytest
from projects.manipulator import embodiment_ak70_tolerance_decision as study


def test_full_coverage_and_inclusive_witness_boundary():
    data, ids, _ = study.read_evidence()
    base=study.decide(data,ids[0],study.CAPS)
    assert base["selected_design"]==ids[0]
    peak=base["worst"]["torque_nm"]
    assert (peak["offset_mm"],peak["phase"])==(1,"encoder")
    at_peak=dict(study.CAPS,torque_nm=peak["value"])
    assert study.decide(data,ids[0],at_peak)["status"]=="eligible"
    just_under=dict(at_peak,torque_nm=math.nextafter(peak["value"],0))
    rejected=study.decide(data,ids[0],just_under)
    assert rejected["selected_design"] is None and rejected["failed"][0]["offset_mm"]==1


def test_missing_sample_or_blocked_task_abstains():
    data, ids, _ = study.read_evidence()
    del data[1]
    d=study.decide(data,ids[0],study.CAPS)
    assert d["status"]=="unknown" and d["selected_design"] is None
    assert {r["phase"] for r in d["unknown"]}==set(study.PHASES)
    data[0]["encoder"]=dict(status="withheld_static", metrics=None,trace_sha256=None,failures=["stress"])
    d=study.decide(data,ids[0],study.CAPS)
    assert d["status"]=="ineligible" and d["unknown"] and d["failed"][0]["reason"]=="withheld_static"


def test_rejects_modified_source_and_invalid_caps(tmp_path):
    (tmp_path/study.NOMINAL[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        study.read_evidence(tmp_path)
    for caps in (dict(study.CAPS,torque_nm=3.71),{},dict(study.CAPS,stress_pa=float("nan"))):
        with pytest.raises(ValueError):
            study.decide({},"nominal",caps)


def test_replay_reproduces_scoped_sensitivity_decisions():
    result=study.report()
    assert result==study.report()
    assert {k:v["status"] for k,v in result["decisions"].items()}==dict(
        registered="eligible",torque_reserve="ineligible",mass_budget="ineligible",stress_budget="ineligible")
