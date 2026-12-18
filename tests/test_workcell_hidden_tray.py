import json

import numpy as np
import pytest

from scripts.workcell_axis_registration import ROOT, ROSTER, load
from scripts.workcell_hidden_tray import fold, study


def test_hidden_centres_do_not_leak_into_fit():
    source = load((ROOT/"complex-workcell-001.glb").read_bytes())
    xy = np.array([source.geometry[name].bounds.mean(axis=0)[[0, 2]] for name in sorted(ROSTER)])
    groups = np.arange(36)//9
    measured = xy @ np.array([[0., -1.], [1., 0.]]) + [.1, .2]
    expected = measured[:9].copy()
    measured[:9] = np.nan
    commands = fold(xy, measured, groups, 0)
    assert commands.shape == (28, 9, 2)
    np.testing.assert_allclose(commands, np.broadcast_to(expected, commands.shape), atol=1e-12)
    with pytest.raises(ValueError, match="nine hidden"):
        fold(xy, measured, groups, 4)


def test_identity_and_one_corrupted_observation():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    assert all(f["always_clear"] == 9 for f in study(raw, candidate=True)["folds"])
    scene = load(raw)
    scene.geometry["bushing-0-1"].apply_translation([.0008, 0., 0.])
    trial = study(scene.export(file_type="glb"), candidate=True)
    assert not trial["matches_web_400"]
    assert trial["folds"][0]["always_clear"] == 9
    for result in trial["folds"][1:]:
        assert result["clear_by_removed_site"]["bushing-0-1"] == 9
        assert result["clear"] < 9


def test_archive_counts_and_disjoint_rosters():
    data = json.loads((ROOT/"workcell-hidden-tray-v1.json").read_bytes())
    assert [row["clear"] for row in data["folds"]] == [0, 6, 0, 0]
    for row in data["folds"]:
        assert set(row["clear_by_removed_site"]) == ROSTER - set(row["hidden_names"])
        assert row["clear"] == sum(v > 0 for v in row["nominal_gap_um"])
        assert row["always_clear"] == min(row["clear_by_removed_site"].values()) == 0
