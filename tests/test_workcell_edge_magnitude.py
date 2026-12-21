import json

from scripts.workcell_edge_magnitude import study
from scripts.workcell_ring_center import ROOT


def test_frozen_limits_near_clearance():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-edge-magnitude-400.json").read_bytes())
    assert doc["limits_um"] == {"radial":7, "x":5}
    near, control, far = [r["trays"] for r in doc["rows"]]
    assert [r["contacts"] for r in near["radial"]] == [0,1,1721,0]
    assert [r["rigid"] for r in near["radial"]] == [6144,0,0,0]
    assert sum(r["contacts"] for r in control["radial"]) == 0
    assert [r["contacts"] for r in far["baseline"]] == [0,0,0,1728]
    for row in doc["rows"]:
        for trays in row["trays"].values():
            for t in trays:
                assert 0 <= t["rigid"] <= 6144
                assert 0 <= t["contact_phases"] <= t["slip"] <= 6144
                assert t["contact_phases"] <= t["contacts"] <= 9*t["contact_phases"]
