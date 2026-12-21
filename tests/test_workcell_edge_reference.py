import json

from scripts.workcell_edge_reference import study
from scripts.workcell_ring_center import ROOT


def test_reference_change_on_fixed_commands():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-edge-reference-400.json").read_bytes())
    scores = [r["scores"] for r in doc["rows"]]
    assert len(scores) == 4
    assert all(s["source"] == dict(rigid=6144, slip=0, contacts=0, contact_phases=0) for s in scores)
    assert [s["export"]["contacts"] for s in scores] == [0,1,1721,0]
    assert [s["ideal_centre_export"]["contacts"] for s in scores] == [0,0,2296,0]
    assert doc["minimum_source_decision_margin_um"]["rigid"] > 5
    assert doc["minimum_source_decision_margin_um"]["slip"] > 8
