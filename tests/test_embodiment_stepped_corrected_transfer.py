import copy
import json

import pytest
from projects.manipulator import embodiment_stepped_corrected_transfer as experiment


def test_regeneration():
    encoded=json.dumps(experiment.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)
    assert (encoded+"\n").encode() == experiment.ARCHIVE.read_bytes()


def test_common_prefix_and_distinct_datums():
    d=json.loads(experiment.ARCHIVE.read_bytes())
    route=experiment.source.radial.previous.pinned(experiment.corrected_route.ARCHIVE,experiment.ROUTE_SHA)
    state=route["release"]
    for leg in route["legs"][:2]:
        state=experiment.control16.terminal(leg,state,24)
    assert d["corrected_handoff"]==state and state!=route["terminal"]
    assert set(d["marks"])=={"0","2"} and d["prior_site"]==1
    for index,row in d["marks"].items():
        assert row["goal_m"]==[x/1000 for x in d["source_task"]["datums_mm"][int(index)]]
        assert row["goal_m"]==d["nominal"][int(index)]["goal_m"]
        experiment.control16.terminal(row,state,16)
        with pytest.raises(ValueError,match="Discontinuous"):
            experiment.control16.terminal(row,route["terminal"],16)


def test_budgets_pool_three_distinct_outcomes_and_preserve_missing():
    d=json.loads(experiment.ARCHIVE.read_bytes())
    route=experiment.source.radial.previous.pinned(experiment.corrected_route.ARCHIVE,experiment.ROUTE_SHA)
    legs=[d["marks"]["0"],route["legs"][2],d["marks"]["2"]]
    for context in d["contexts"].values():
        caps=context["caps"]
        assessed=all(leg["status"]=="passed" and leg["run"]["peak_requested_nm"]<=caps["requested_nm"]
                     and leg["run"]["stress_pa"]<=caps["stress_pa"]
                     and leg["run"]["trace"][-1]["error_m"]<=caps["tracking_m"] for leg in legs)
        assert (context["candidate"]["status"]=="passed") == (assessed and d["mass_kg"]<=caps["mass_kg"])
    blocked=copy.deepcopy(legs)
    blocked[2].update(status="blocked",run=None)
    outcome=experiment.heavy.evaluate(blocked,d["mass_kg"],d["contexts"]["registered"]["caps"])
    assert outcome["status"]!="passed" and outcome["unobserved_physics"]==[2]
