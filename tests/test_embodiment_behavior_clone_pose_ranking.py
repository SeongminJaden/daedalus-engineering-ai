from itertools import combinations
import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_behavior_clone_pose_ranking as model


def test_all_triples_rank_and_reproduce():
    result = model.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-pose-ranking-v1.json"
    assert result == json.loads(path.read_text())
    rows = result["ranking"]["cases"]
    assert len(rows) == 28
    assert {tuple(r["ticks"]) for r in rows} == {(0,a,b) for a,b in combinations(range(12,97,12),2)}
    assert [r["ticks"] for r in rows if r["decision"]=="separated"] == [
        [0,36,72],[0,36,60],[0,36,84],[0,36,96],[0,48,72]]
    assert sum(r["decision"]=="ambiguous" for r in rows) == 23
    assert [r["margin_nm"] for r in rows] == sorted([r["margin_nm"] for r in rows],reverse=True)
    assert abs(rows[0]["margin_nm"] - .0004019178254) < 1e-10


def test_perturbed_best_respects_pose_load_and_reading_bounds():
    j = model.study()["perturbation"]
    assert j["ticks"] == [0,36,72]
    assert j["ambiguity_witness_bound_deg"] == .05
    q, nominal = np.array(j["actual_q_rad"]),np.array(j["nominal_q_rad"])
    lo,hi = np.array(j["joint_limits_rad"]).T
    assert np.all(q>=lo) and np.all(q<=hi)
    assert np.max(np.rad2deg(abs(q-nominal))) <= .05+1e-12
    for w in j["models"]:
        assert .2 <= w["mass_kg"] <= .3 and max(np.abs(w["center_tool_m"])) <= .1
        assert np.max(abs(np.subtract(w["ideal_nm"],j["common_offset_corrected_readings_nm"]))) < .001
