import json

import numpy as np

from scripts.workcell_bore_entry import ROOT, approach, classify, load, study


def test_full_sweep_and_shallow_checks():
    result = study()
    assert result == json.loads((ROOT/"workcell-bore-entry-v1.json").read_bytes())
    assert [r["clear_then_blocked"] for r in result["counts"]["visual"]] == [36, 35, 17, 0]
    for case in result["cases"]:
        bracket = case["depth_bracket_mm"]
        assert case["mid_bore_contact"] == (bracket is not None)
        if bracket:
            assert 0 < bracket[1] - bracket[0] <= 1e-5
            assert classify(bracket, sum(bracket)/2) == "unresolved"


def test_known_shift_enters_then_contacts():
    mesh = next(iter(load((ROOT/"workcell-bushing-collision-v1.glb").read_bytes()).geometry.values()))
    assert approach(mesh, np.zeros(2)) is None
    bracket = approach(mesh, np.array([.00005, 0.]))
    assert classify(bracket, .95) == "clear"
    assert classify(bracket, .98) == "contact"
