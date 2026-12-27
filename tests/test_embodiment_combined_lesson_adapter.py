import copy
import json
import math
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_combined_lesson_adapter as study


@pytest.fixture(scope="module")
def report():
    archive=os.getenv("COMBINED_LESSON_ARCHIVE")
    return json.loads(Path(archive).read_bytes()) if archive else study.audit()


def test_registered_lesson_fit_does_not_use_source_evaluations(report):
    ico,shell=map(study.io.pinned,(study.ICO,study.SHELL))
    expected=report["model"]
    for doc in (ico,shell):
        for k in set(doc)-{"training","model"}:
            doc[k]={"changed":"unavailable evaluation output"}
    assert study.fit(ico,shell)==expected
    altered=copy.deepcopy(shell)
    altered["training"][0]["label_m"][0]+=.001
    with pytest.raises(ValueError,match="training split"):
        study.fit(ico,altered)
    assert expected["sha256"]==study.io.digest(expected["body"]) and expected["body"]["training_count"]==30


def test_all_preregistered_cases_and_separation(report):
    tests=study.planned_tests()
    assert study.io.digest(tests)==study.io.digest(report["protocol"]["cases"])
    assert report["protocol_sha256"]==study.io.digest(report["protocol"])
    assert report["total"]==report["eligible"]==24
    assert report["physical_execution"] is None
    teacher=study.relay.sim.source.radial.bc.teacher()
    for test,r in zip(tests,report["rows"],strict=True):
        assert math.dist(test["tool_m"],test["goal_m"])==pytest.approx(test["radius_mm"]/1000.)
        assert r["eligible"] and min(r["training_delta_gap_m"],r["historical_delta_gap_m"])>=.004
        assert r["spacing"]["eligible"] and r["spacing"]["historical_gap_m"]>=.020
        ref=[t+teacher["gain"]*d for t,d in zip(test["tool_m"],test["delta_m"],strict=True)]
        for method,action in r["results"].items():
            expected=test["radius_mm"]<= (40 if method=="frozen" else 75)
            assert (action["command_m"] is not None)==expected
            if expected:
                assert math.dist(ref,action["command_m"])==action["teacher_error_m"]<1e-12
            else:
                assert action["status"]=="abstained" and action["teacher_error_m"] is None
    assert [report["summary"][k]["issued"] for k in ("frozen","shell","combined")]==[8,16,16]
