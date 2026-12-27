from copy import deepcopy

import pytest
from projects.manipulator import embodiment_route_policy_design as route


@pytest.fixture(scope="module")
def result():
    return route.report()


def test_selection_and_censoring(result):
    assert result["selected"] == ["short","radial"]
    radial,reg,*nominal = result["rows"]
    assert radial["marks"][0]["end_sha256"] == radial["marks"][1]["start_sha256"]
    entry,drain = reg["marks"]
    assert entry["status"] == "static_failed"
    assert not entry["static"]["checks"]["position"]
    assert entry["trace_sha256"] is None and drain["status"] == "blocked_predecessor"
    assert all(r["marks"][0]["status"]=="mass_failed" for r in nominal)
    assert result["separate_regression_drain_diagnostic"]["start_sha256"] == radial["marks"][0]["end_sha256"]


@pytest.mark.parametrize("key,value",[("start_kind","prescribed"),("start_sha256","other"),
                                      ("checks",{"tracking":False}),("trace_sha256",None)])
def test_reject_unverified_route(result,key,value):
    rows = deepcopy(result["rows"])
    first, second = rows[0]["marks"]
    second[key] = value
    assert route.choose(rows,first["start_sha256"]) is None
