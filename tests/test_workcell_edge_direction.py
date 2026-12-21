import json
from scripts.workcell_edge_direction import fit, study
from scripts.workcell_ring_center import ROOT


def test_largest_clean_limit_or_withhold():
    grid = [dict(limit_um=k, contacts=int(k>=3)) for k in range(1,11)]
    assert fit(grid)==2
    assert fit(grid[2:])==0


def test_frozen_gates_on_oblique_slips():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-edge-direction-400.json").read_bytes())
    train,*views = doc["rows"]
    assert train["width_px"] == 2048 and train["angle_deg"] == 0
    assert [r["angle_deg"] for r in views] == list(range(0,360,15))
    for rule, limit in (("radial",7),("x",5)):
        assert fit(doc["training"][rule]) == limit
        assert all(r["selected"][rule]["limit_um"] == limit for r in views)
        assert sum(r["selected"][rule]["rigid"] for r in views) == 6144
    assert all(r["selected"]["radial"]["contacts"] == 0 for r in views)
    assert [(r["angle_deg"],r["selected"]["x"]["contacts"]) for r in views
            if r["selected"]["x"]["contacts"]] == [(45,342)]
