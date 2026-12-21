import copy
import json
import math

import pytest

from projects.manipulator import embodiment_riser_bracket_selector as model


def test_frozen_scenarios_and_provenance():
    fixture=model.fixed.wall.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    archive=json.loads((fixture.ROOT/"embodiment-riser-bracket-selector-v1.json").read_text())
    assert model.study()==archive
    assert [e["selected"] for e in archive["examples"]]==[
        ["wall_596_estimator_592"],["wall_596_estimator_596"],["wall_594_estimator_592"],[]]
    assert all("position_um_exceeds_limit" in r["failure_reasons"] for r in archive["examples"][-1]["candidates"])
    assert sum(len(d["phase_cases"]) for d in archive["designs"])==6


def test_inclusive_thresholds_ties_and_missing_coverage():
    _,records=model.roster()
    design=records[0]
    tied=dict(design,design="tie")
    p=max(c["terminal_position_m"] for c in design["phase_cases"])*1e6
    a=max(c["terminal_angle_rad"] for c in design["phase_cases"])*1e3
    assert model.query([design,tied],p,a)["selected"]==[design["design"],"tie"]
    assert not model.query([design],math.nextafter(p,0),a)["selected"]
    assert not model.query([design],p,math.nextafter(a,0))["selected"]
    for bad in (dict(design,phase_cases=design["phase_cases"][:1]),dict(design,eligible=False)):
        assert model.query([bad],p,a)["status"]=="infeasible"
    missing=copy.deepcopy(design)
    missing["phase_cases"][0]["terminal_position_m"]=float("nan")
    assert model.query([missing],p,a)["candidates"][0]["failure_reasons"]==["unassessed_terminal_position_m"]
    for limit in (-1,float("nan"),float("inf")):
        with pytest.raises(ValueError):
            model.query(records,1,limit)
