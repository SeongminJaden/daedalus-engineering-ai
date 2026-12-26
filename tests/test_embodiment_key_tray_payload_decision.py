import hashlib

import pytest

from projects.manipulator import embodiment_key_tray_payload_decision as study


def test_observed_options_and_different_causes_of_abstention():
    d=study.audit()
    scenarios=d["scenarios"]
    assert scenarios["nominal"]["choice"]=="4.0/20"
    for name in ("load_step","two_load","commissioned_225"):
        assert scenarios[name]["choice"] is None
    opts=scenarios["load_step"]["options"]
    assert sum(r["status"]=="failed" for r in opts.values())==5
    assert opts["4.05/20"]["status"]=="unknown"
    assert all(r["status"]=="unknown" for r in scenarios["commissioned_225"]["options"].values())
    assert opts["4.0/32"]["scores"]["225"]["margins"]["stress_pa"]<0
    assert opts["4.1/32"]["scores"]["225"]["margins"]["requested_nm"]<0
    assert hashlib.sha256(study.retime.data.dataset.prior.encoded(d).encode()).hexdigest()==(
        "e019214f92e8224ec7fe662b2554040c9a31751aa7dc25af3f37a4c805928170")


def test_unmeasured_full_roster_and_gate_tamper():
    designs,rows,_,_=study.observations()
    assert study.decide(designs,rows,[250])["choice"] is None
    assert all(r["status"]=="unknown" for r in study.decide(designs,rows,[250])["options"].values())
    rows["4.0",225,32]["checks"]["peak_stress"]=True
    with pytest.raises(ValueError,match="gate"):
        study.decide(designs,rows,[225])


def test_no_imputation_when_only_lighter_run_removed():
    designs,rows,_,_=study.observations()
    del rows["4.0",200,20]
    assert study.decide(designs,rows,[200])["choice"]=="4.1/20"
