import json

import pytest
from projects.manipulator import embodiment_lateral_policy_design_choice as study

CAPS=dict(mass_kg=.36,error_m=.001,stress_pa=100000.,torque_nm=4.)


def inputs():
    return [json.loads(study.entry.SOURCE.with_name(f"embodiment-{n}-v1.json").read_bytes()) for n in study.PINS]


def test_complete_coverage_and_abstentions():
    result=study.audit(**CAPS)
    assert result["frontier"]==[] and len(result["candidates"])==4
    for c in result["candidates"]:
        assert c["status"]=="ineligible" and "off_axis:abstained" in c["failures"]
        row=c["sites"][1]
        assert row["metrics"] is row["gates"] is row["trace_sha256"] is None
        assert c["objectives"] is None


def test_single_target_frontiers_sensitivity_and_equality():
    expected=lambda w:dict(wall_mm=w,policy="adapted")
    full=study.audit(["lateral"],**CAPS)
    assert full["frontier"]==[expected("3.5"),expected("4.0")]
    thin=next(c for c in full["candidates"] if c["wall_mm"]=="3.5" and c["policy"]=="adapted")
    assert study.audit(["lateral"],**thin["objectives"])["frontier"]==[expected("3.5")]
    assert study.audit(["lateral"],**dict(CAPS,stress_pa=85000))["frontier"]==[expected("4.0")]
    assert study.audit(["lateral"],**dict(CAPS,torque_nm=3.6))["frontier"]==[expected("3.5")]
    assert study.audit(["lateral"],**dict(CAPS,torque_nm=3.6,stress_pa=85000))["frontier"]==[]


def test_missing_evidence_is_unknown_and_mispairing_refused():
    data,donor=inputs()
    run=data["evaluation"]["3.5"]["sites"][0]["adapted"]["run"]
    run["metrics"]["peak_requested_nm"]=None
    report=study.evaluate(data,donor,["lateral"],CAPS)
    assert report["candidates"][1]["status"]=="unknown" and report["candidates"][1]["objectives"] is None
    data["evaluation"]["3.5"]["start_sha256"]="unverified"
    with pytest.raises(ValueError,match="start mismatch"):
        study.evaluate(data,donor,["lateral"],CAPS)
    with pytest.raises(ValueError,match="distinct"):
        study.audit(["development"],**CAPS)
