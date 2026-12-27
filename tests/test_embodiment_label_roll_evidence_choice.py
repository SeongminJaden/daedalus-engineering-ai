import pytest
from projects.manipulator import embodiment_label_roll_evidence_choice as study


def test_deadlines_and_independent_release_coverage():
    light=study.decide(125,1.5,3.7,92000)["selected"]
    assert (light["ticks"],light["commissioned_g"])==(48,125)
    short=study.decide(150,1.5,3.7,92000)
    assert short["disposition"]=="insufficient_evidence"
    assert {r["status"] for r in short["results"] if r["ticks"]==48}=={"conditional_only","unknown"}
    long=study.decide(150,2.,3.7,92000,False)
    assert long["selected"]["commissioned_g"]==150
    assert long["selected"]["stress_phase"]=="commissioning_move"
    assert study.decide(175,2,3.7,92000)["selected"] is None


def test_caller_caps_are_phase_wide_and_cannot_override_failed_gates():
    r=study.decide(150,2,3.7,90080,False)
    assert (r["selected"]["ticks"],r["selected"]["commissioned_g"])==(64,125)
    own=next(x for x in r["results"] if x["commissioned_g"]==150)
    assert own["stress_margin_pa"]<0 and own["reasons"]==["caller_stress"]
    wide=study.decide(150,1.5,10,200000,False)
    assert wide["selected"] is None and wide["disposition"]=="no_eligible_observed_option"
    assert {"torque_budget","stress_budget"}<=set(wide["results"][0]["reasons"])


def test_tampering_invalid_caps_and_round_trip(tmp_path):
    (tmp_path/study.ROOT_REF[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        study.decide(125,2,3.7,92000,root=tmp_path)
    with pytest.raises(ValueError):
        study.decide(125,2,float("nan"),92000)
    assert study.fmt.digest(study.report())==study.fmt.digest(study.report())
