from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_connector_robust_choice as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_regeneration_and_governing_scenarios(report):
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    joint = report["decisions"]["joint"]
    assert joint["frontier"]==[study.choice.AK10,study.choice.AK80]
    for part,r in joint["rows"].items():
        for k,witness in r["observed_peaks"].items():
            assert witness["value"]==max(report["evidence"][p][part]["observed_peaks"][k]["value"] for p in study.PAYLOADS)
        assert witness is not None
        assert r["observed_peaks"]["torque_nm"]["payload"]=="150g"
        assert r["observed_peaks"]["task_error_m"]["payload"]=="125g"
        assert all(report["evidence"][p][part]["source_passes"]==3 for p in study.PAYLOADS)


def test_limits_and_frontier_selection(report):
    evidence = report["evidence"]
    run = lambda req,**kwargs:study.decision(evidence,req,dict(study.LIMITS,**kwargs))["frontier"]
    assert run(["125g"],stress_pa=95000.)==[study.choice.AK10,study.choice.AK80]
    assert not run(study.PAYLOADS,stress_pa=95000.)
    assert run(study.PAYLOADS,torque_nm=3.65)==[study.choice.AK10]
    assert run(study.PAYLOADS,mass_kg=1.20)==[study.choice.AK80]
    assert not run(study.PAYLOADS,deadline_s=.4999)
    assert len(run(study.PAYLOADS,deadline_s=.5))==2


def test_missing_evidence_and_failed_gate(report):
    evidence = deepcopy(report["evidence"])
    del evidence["150g"][study.choice.AK10]
    evidence["125g"][study.choice.AK80]["failures"].append(["movement","stock"])
    result = study.decision(evidence,study.PAYLOADS,dict(study.LIMITS,displacement_m=None))
    assert result["rows"][study.choice.AK10]["status"]=="unknown"
    assert result["rows"][study.choice.AK80]["status"]=="ineligible"
    assert not result["frontier"]
    with pytest.raises(ValueError):
        study.decision(evidence,["200g"],study.LIMITS)
