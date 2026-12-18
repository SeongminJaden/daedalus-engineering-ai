import json

import numpy as np
import pytest

from scripts.workcell_axis_registration import ROOT, load
from scripts.workcell_flange_centers import circle, study


def test_hull_center_ignores_duplicate_and_interior_vertices():
    angles = np.array([0., .6, 1.7, 2.6, 4., 5.])
    origin = np.array([.9, -.55])
    rim = origin + .027*np.column_stack((np.cos(angles), np.sin(angles)))
    center, info = circle(np.vstack([rim, rim[0], origin]))
    np.testing.assert_allclose(center, origin, atol=1e-12)
    assert info["vertices"] == 6 and info["radius_mm"] == pytest.approx(27.)
    with pytest.raises(ValueError, match="noncollinear"):
        circle(np.array([[1, 0], [2, 0], [3, 0]]))


def test_identity_and_one_bad_visual_center():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    ok = study(raw, candidate=True)["methods"]["circle"]
    assert all(row["always_clear"] == 9 for row in ok["hidden"])
    scene = load(raw)
    scene.geometry["bushing-0-1"].apply_translation([.0008, 0, 0])
    bad = study(scene.export(file_type="glb"), candidate=True)["methods"]["circle"]
    assert bad["direct"]["cleared"] == 35
    assert bad["other_35"]["cleared"] == 1
    assert bad["other_35"]["gap_um"]["bushing-0-1"] > 0


def test_masks_match_prior_box_study():
    report = json.loads((ROOT/"workcell-flange-centers-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-hidden-tray-v1.json").read_bytes())
    assert report["visual_sha256"] == old["visual_sha256"]
    for new, prior in zip(report["methods"]["box"]["hidden"], old["folds"], strict=True):
        assert new == {k:prior[k] for k in new}
