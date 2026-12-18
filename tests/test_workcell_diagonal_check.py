import json

import numpy as np
import pytest

from scripts.workcell_diagonal_check import ROOT, diagnose, study


def test_disagreement_uses_no_target_observation():
    grid = np.indices((3, 3)).reshape(2, -1).T*.07
    tray = np.arange(9)
    measured = grid.copy()
    measured[4] = np.nan
    measured[[0, 8], 0] += 41e-6
    _, separation, alarm = diagnose(grid, measured, tray, 4)
    assert alarm and separation == pytest.approx(41.)
    with pytest.raises(ValueError):
        diagnose(grid, measured, tray, 8)


def test_shared_shift_is_invisible_to_disagreement():
    r = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert r["source"] == r["visual"]
    nominal, shifted = r["source"], r["shared_shift_30um_x"]
    assert nominal["alarms"] == shifted["alarms"] == nominal["missed"] == 0
    assert shifted["missed"] == shifted["mean_blocked"] == 20
    for a,b in zip(nominal["rows"], shifted["rows"], strict=True):
        assert a["separation_um"] == pytest.approx(b["separation_um"], abs=1e-8)


def test_export_scores_reconcile_with_diagonal_pairs():
    r = json.loads((ROOT/"workcell-diagonal-check-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-marker-pair-v1.json").read_bytes())
    assert r["visual_sha256"] == prior["visual_sha256"]
    for row in r["visual"]["rows"]:
        gaps = [c["visual"]["gap_um"] for c in prior["cases"] if c["target"] == row["target"]]
        assert len(gaps) == 2 and gaps == pytest.approx(row["gaps_um"])
        assert row["alarm"] == (row["separation_um"] > 40.)
    assert r["visual"]["alarms"] == 7 and r["visual"]["missed"] == 13
