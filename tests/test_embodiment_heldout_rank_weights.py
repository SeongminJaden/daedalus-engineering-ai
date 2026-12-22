from fractions import Fraction
import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_heldout_rank_weights as weights


def test_archive_witnesses_and_grid_coverage():
    doc = weights.study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-heldout-rank-weights-v1.json"
    assert json.loads(json.dumps(doc)) == json.loads(path.read_bytes())
    assert doc["default_selection"] is None
    for scope in doc["scopes"].values():
        assert scope["winners_on_entire_closed_simplex"] == []
        sets = scope["grid_winner_sets"]
        assert sum(s["count"] for s in sets) == scope["grid_points"] == 495
        for s in sets:
            w = s["example_weight_numerators"]
            assert sum(w) == 8
            score = {k:sum(Fraction(r)*n for r,n in zip(rs,w))
                     for k,rs in scope["normalized_ranks"].items()}
            assert s["designs"] == sorted(k for k,v in score.items() if v == min(score.values()))
        assert all(rs[3] == rs[4] for rs in scope["normalized_ranks"].values())
        assert len([s for s in sets if len(s["designs"]) == 1]) == 6


def test_ties_robustness_constant_objectives_and_missing_value():
    tied = {"A":[1,2,3,4,4], "B":[1,2,3,4,4], "C":[2,2,3,3,3]}
    result = weights.sensitivity(tied, denominator=2)
    assert result["winners_on_entire_closed_simplex"] == ["A","B"]
    assert any(s["designs"] == ["A","B","C"] for s in result["grid_winner_sets"])
    assert result["normalized_ranks"]["C"] == ["1","0","0","1","1"]
    with pytest.raises(ValueError, match="Incomplete"):
        weights.normalized_ranks({"A":[1,2,float("nan"),4,4]})
