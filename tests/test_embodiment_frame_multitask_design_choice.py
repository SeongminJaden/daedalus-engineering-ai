import pytest
from projects.manipulator import embodiment_frame_multitask_design_choice as study

BOTH=dict(label_roll=2.,drain_collar=2.)


def test_two_independent_tasks_same_release_only():
    result=study.decide(150,BOTH,3.7,92000,False)
    chosen=result["selected"]
    assert chosen["method"]=="radial" and chosen["ticks"]=={"label_roll":64,"drain_collar":64}
    w=list(chosen["witnesses"].values())
    assert w[0]["release"]==w[1]["release"] and w[0]["trace"]!=w[1]["trace"]
    assert any("incompatible_commissioning_releases" in o["failed"] for o in result["options"])
    hull=study.decide(150,BOTH,3.7,92000,methods=("hull",))
    assert hull["selected"] is None
    assert any(o["witnesses"]["drain_collar"] and o["witnesses"]["drain_collar"]["trace"] is None for o in hull["options"])


def test_coverage_and_caps_without_extrapolation():
    for deadlines in (dict(BOTH,label_roll=1.5),dict(BOTH,drain_collar=1.5)):
        result=study.decide(150,deadlines,3.7,92000)
        assert result["disposition"]=="insufficient_evidence"
    assert study.decide(125,BOTH,3.7,92000)["selected"] is None
    assert study.decide(150,BOTH,3.7,92000,design_sha256="unassessed")["disposition"]=="insufficient_evidence"
    result=study.decide(150,BOTH,3.7,90080)
    actual=next(o for o in result["options"] if o["method"]=="radial" and set(o["ticks"].values())=={64})
    assert actual["status"]=="ineligible"
    assert actual["witnesses"]["drain_collar"]["limiting_phases"]["stress_pa"]=="commissioning_move"


def test_invalid_request_and_altered_sources(tmp_path):
    with pytest.raises(ValueError):
        study.decide(150,BOTH,3.7,float("nan"))
    (tmp_path/study.LABEL[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        study.evidence(tmp_path)
