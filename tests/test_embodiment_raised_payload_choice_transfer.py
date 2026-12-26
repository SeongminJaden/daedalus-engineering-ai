import copy
import pytest
from projects.manipulator import embodiment_raised_payload_choice_transfer as study


def test_regeneration_and_uncovered_payload():
    d=study.audit()
    assert study.dataset.encoded(d).encode()==study.ARCHIVE.read_bytes()
    assert sum(v["policy_status"]=="passed" for v in d["contexts"].values())==3
    for x in d["contexts"].values():
        if x["frozen_wall"] is None:
            assert x["policy_status"]=="abstained" and x["frozen_result"] is None
        else:
            assert x["frozen_result"]["required_two_loads"]["status"]=="unassessed"
            assert len(x["frozen_result"]["required_two_loads"]["missing"])==3


def test_target_failure_does_not_change_frozen_choice():
    d=study.audit()
    seal=copy.deepcopy(d["selection"])
    designs=d["designs"]
    designs["4.0"]["loads"]["125"][0].update(status="abstained",metrics=None)
    score=study.score(seal,designs)["stress_reserve"]
    assert score["fixed_gauges"]["3.5"]["observed_125g"]["status"]=="passed"
    assert score["frozen_wall"]=="4.0" and score["policy_status"]=="failed"
    assert seal==d["selection"]


def test_tampering():
    d=study.audit()
    d["selection"]["payload"]["choices"]["mass_reserve"]["wall"]="4.0"
    with pytest.raises(ValueError,match="seal"):
        study.score(d["selection"],d["designs"])
    with pytest.raises(ValueError,match="pin"):
        study.pinned(study.route.ARCHIVE,"0"*64)
