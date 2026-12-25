import json
import pytest
from projects.manipulator import embodiment_radial_commissioned_choice as study

CAPS=dict(mass_kg=.36,stress_pa=100000.,torque_nm=4.,arch_s=4.,vertical_approach_s=11.25)


def load():
    return {k:json.loads(study.route.entry.SOURCE.with_name("embodiment-"+k+"-v1.json").read_bytes()) for k in study.PINS}


def test_required_coverage_and_witnesses():
    r=study.audit(**CAPS)
    assert r["eligible_wall_mm"]==["4.0"]
    thin,thick=r["candidates"]["3.5"],r["candidates"]["4.0"]
    assert thin["status"]=="unknown" and thin["tasks"]["vertical_approach"] is None
    assert thin["tasks"]["arch"]["completion_s"]==4 and thick["tasks"]["vertical_approach"]["completion_s"]==11.25
    assert r["excluded_prescribed_3_5mm_vertical_control"]["checks"]["stress_pa"] is False
    src=load()["radial-vertical-wall-commissioning"]
    peaks=thick["tasks"]["vertical_approach"]["observed_peaks"]
    assert peaks["stress_pa"]["value"]==src["sites"][3]["movement"]["metrics"]["peaks"]["stress_pa"]["stress_pa"]
    assert peaks["stress_pa"]["trace_sha256"]==src["sites"][3]["movement"]["trace_sha256"]


@pytest.mark.parametrize("key,value",[("mass_kg",.35),("stress_pa",99000),("torque_nm",3.7),("vertical_approach_s",11.24),("arch_s",3.99)])
def test_sensitivity_and_missing_caps(key,value):
    assert study.audit(**dict(CAPS,**{key:value}))["candidates"]["4.0"]["status"]=="infeasible"
    assert study.audit(**dict(CAPS,**{key:None}))["candidates"]["4.0"]["status"]=="unknown"


def test_reject_changed_protocol_and_preserve_missing_measurement():
    d=load()
    d["radial-arch-wall-commissioning"]["model_sha256"]="other"
    with pytest.raises(ValueError,match="Mismatched"):
        study.observations(d)
    cases=study.observations(load())
    cases["4.0"]["vertical_approach"]["phases"][1]["stress_pa"]=None
    assert study.decide(cases,CAPS)["4.0"]["status"]=="unknown"
    cases["4.0"]["vertical_approach"]["phases"][2]["checks"]["stock"]=False
    c=study.decide(cases,CAPS)["4.0"]
    assert c["status"]=="infeasible" and c["unknown"] and c["failures"]
