import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_load_triples as model


def test_complete_screen_and_independent_best_bound():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-load-triples-v1.json"
    result = model.study()
    assert result == json.loads(path.read_text())
    rows = result["cases"]
    assert [r["ticks"] for r in rows] == [[0,60,t] for t in (12,24,36,48,72,84,96)]
    assert [r["ticks"][-1] for r in rows if r["decision"] == "separated"] == [36]
    assert result["best_tick"] == 36
    assert abs(result["best_margin_nm"] - 0.000219491897) < 1e-10
    for row in rows:
        assert sum(abs(np.array(row["projection_weights"]))) <= 1 + 1e-14
        assert abs(row["certified_gap_lower_nm"]-row["direct_witness_gap_nm"]) < 2e-12


def test_remaining_pairs_have_realizable_overlap_at_all_three_poses():
    for row in model.study()["cases"]:
        if row["decision"] == "separated":
            continue
        assert row["decision"] == "ambiguous"
        w2,w3 = row["witnesses"]
        common = (np.array(w2["torque_nm"])+w3["torque_nm"])/2
        assert common.shape == (6,)
        for w in (w2,w3):
            assert .2-1e-12 <= w["mass_kg"] <= .3+1e-12
            assert np.max(np.abs(w["center_tool_m"])) <= .1+1e-12
            assert max(abs(common-w["torque_nm"])) <= .001
