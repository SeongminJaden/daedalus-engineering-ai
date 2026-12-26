import copy
import pytest
from projects.manipulator import embodiment_observed_design_search as study


def test_socket_ranking_and_observed_controls():
    report=study.audit()
    socket=report["socket"]
    assert socket["selected"] is None
    assert [r["status"] for r in socket["rows"]]==["abstained"]*2
    assert all(r["physics"] is None for r in socket["rows"])
    assert socket["diagnostic_order"]==[r["key"]["start"]["identity"]["arm_sha256"]
                                        for r in sorted(socket["rows"],key=lambda r:r["support_margin_m"])]
    control=report["indicator_control"]
    assert all(r["status"]=="feasible" and len(r["physics"]["trace_sha256"])==3 for r in control["rows"])
    assert control["selected"]==control["rows"][0]["key"]
    heavy=report["common_clock_control"]["rows"][1]
    assert heavy["support_margin_m"]<0 and heavy["status"]=="unknown_execution" and heavy["physics"] is None


def test_unknown_release_and_stricter_caps():
    catalog,keys=study.inventory()
    goal=catalog[1]["goal_m"]
    changed=copy.deepcopy(keys[0])
    changed["start"]["release_sha256"]="another-release"
    result=study.search(catalog,[changed,keys[1]],goal,[64,48],dict(study.choice.CAPS,stress_pa=91000))
    assert [r["status"] for r in result["rows"]]==["unknown_query","failed"]
    assert result["selected"] is None
    with pytest.raises(ValueError,match="Conflicting"):
        study.search(catalog+[catalog[1]],keys,goal,[64,48],study.choice.CAPS)


def test_missing_trace_cannot_be_selected():
    catalog,keys=study.inventory()
    catalog[1]["physics"]["trace_sha256"] = None
    result=study.search(catalog,keys,catalog[1]["goal_m"],[64,48],study.choice.CAPS)
    assert result["rows"][0]["status"]=="unknown_execution"
    assert result["selected"]==keys[1]
