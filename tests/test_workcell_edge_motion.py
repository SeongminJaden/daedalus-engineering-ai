import json
import numpy as np

from scripts.workcell_edge_motion import components, study
from scripts.workcell_ring_center import ROOT


def test_correction_retains_measurement_error_and_turn():
    turn = np.exp(1j*np.array([0.01,-0.03]))
    cases = components(np.array([21+2j,19-1j]),turn)
    np.testing.assert_array_equal(cases["subtract_known_slip"][0],[1+2j,-1-1j])
    np.testing.assert_array_equal(cases["subtract_known_slip"][1],turn)
    np.testing.assert_array_equal(cases["translation"][1],np.ones(2))


def test_same_phases_and_paired_contact_changes():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-edge-motion-400.json").read_bytes())
    low, high = doc["rows"]
    assert high["scores"]["x_only"]["contacts_per_phase"] == [9,9]
    assert low["scores"]["translation"]["new_contacts"] == 63
    assert low["scores"]["translation"]["removed_contacts"] == 14
    for row in doc["rows"]:
        scores = row["scores"]
        for key in ("rotation","z_only","subtract_known_slip","nominal"):
            assert scores[key]["min_gap_um"] > 0
        for result in scores.values():
            assert len(result["contacts_per_phase"]) == len(row["phase_px"])
            assert result["contacts"] == scores["full"]["contacts"] + result["new_contacts"] - result["removed_contacts"]
