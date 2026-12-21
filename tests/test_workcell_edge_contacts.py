import json
import numpy as np

from scripts.workcell_edge_contacts import score, study
from scripts.workcell_ring_center import ROOT


def test_boundary_and_withheld_contact():
    gaps = np.array([[0.,-1.],[-2.,-3.],[1.,2.]])
    result = score(gaps,np.array([True,False,True]))
    assert result == dict(accepted=2, contact_phases=1, contacts=2, by_bore=[1,1], minimum_gap_um=-1.)
    assert score(gaps,np.zeros(3,dtype=bool))["minimum_gap_um"] is None


def test_edge_only_failures_are_local_to_tray_two():
    data = study()
    assert data == json.loads((ROOT/"workcell-edge-contacts-400.json").read_bytes())
    assert len(data["rows"]) == 16
    for row in data["rows"]:
        scores = row["scores"]
        assert scores["edge_probe"]["contacts"] == 0
        if row["motion"] == "rigid" or row["tray"] != 2:
            assert all(s["contacts"] == 0 for s in scores.values())
            continue
        count, hits, extra = (58,431,428) if row["width_px"] == 2048 else (2,18,18)
        assert len(row["edge_slips"]) == scores["edge_raw"]["contact_phases"] == count
        assert sum(len(p["contact_indices"]) for p in row["edge_slips"]) == hits
        assert scores["additional_edges"]["contacts"] == extra
