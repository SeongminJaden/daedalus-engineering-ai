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
