import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_phase_consensus import study, votes


def test_count_phases_once_per_site():
    a = np.zeros((9, 4, 25))
    b = a.copy()
    b[:4, :2] = .001
    b[4, 2] = -.001
    assert votes(a, b) == dict(center=True, count=5, per_pixel=[4, 4, 1, 0])
    with pytest.raises(ValueError):
        votes(a, b[:-1])
    b[0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        votes(a, b)


def test_translation_archive():
    result = study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-phase-consensus-v1.json"
    assert json.loads(json.dumps(result)) == json.loads(path.read_text())
    assert len(result["rows"]) == 82
    assert sorted(r["count"] for r in result["rows"] if not r["signed_distance_um"]) == [0, 1]
    for group in ("axial", "diagonal"):
        scores = result["totals"][group]
        assert scores["center"] == scores["majority"] == dict(detected=32, false_alarm=8)
        assert scores["unanimous"] == dict(detected=32, clear=8)


def test_boundary_misses_diagonal_contact_even_away_from_roundoff():
    result = study(boundary=True)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-phase-boundary-v1.json"
    assert json.loads(json.dumps(result)) == json.loads(path.read_text())
    rows = result["rows"]
    assert len({(r["node"], r["direction"], r["signed_distance_um"]) for r in rows}) == len(rows) == 144
    assert result["totals"]["axial"]["unanimous"] == dict(clear=31, false_alarm=18, detected=23)
    assert result["totals"]["diagonal"]["unanimous"] == dict(clear=50, missed=22)
    deep = [r for r in rows if len(r["direction"]) > 1 and abs(r["signed_distance_um"]) >= 18]
    assert len(deep) == 16
    assert all(r["gap_um"] < -.98 and r["count"] < 9 for r in deep)
