import json
from pathlib import Path

from projects.manipulator import embodiment_heldout_normalization as audit


def test_archive_reproduces_prior_grid_and_normalization_differences():
    doc = audit.study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-heldout-normalization-v1.json"
    assert json.loads(json.dumps(doc)) == json.loads(path.read_bytes())
    for name, count in [("all_accepted_peaks",112), ("common_peaks",101)]:
        report = doc["scopes"][name]
        assert report["comparisons"]["dense_vs_minmax"]["changed_winner_sets"] == count
        for histogram in report["histograms"].values():
            assert sum(r["count"] for r in histogram) == report["grid_size"] == 495
            assert any(len(r["designs"]) > 1 for r in histogram)
    assert doc["default_selection"] is None


def test_simplex_vertices_constant_columns_ties_and_change_of_units():
    rows = {"A":[1,4,1,1,1], "B":[2,4,1,2,2], "C":[2,4,1,2,2]}
    grid = audit.sweep(rows, 60)
    assert len(grid) == 495 and all(sum(w) == 8 and min(w) >= 0 for w in grid)
    assert all(v == ("A",) for v in grid[(8,0,0,0,0)].values())
    assert all(v == ("B","C") for v in grid[(0,0,0,8,0)].values())
    assert all(v == ("A","B","C") for v in grid[(0,0,8,0,0)].values())
    assert grid == audit.sweep({k:[1000*r[0], *r[1:]] for k,r in rows.items()}, 60)
