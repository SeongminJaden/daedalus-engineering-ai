import json

import numpy as np
import pytest

from scripts.workcell_fit_components import ROOT, components, study


def test_rotation_about_centroid_is_origin_invariant():
    x = np.array([[0., 1.], [1., 1.], [2., 0.]])
    pivot = x.mean(axis=0)
    y = (x-pivot) @ np.array([[0., 1.], [-1., 0.]]) + pivot + [.4, .2]
    for origin in (np.zeros(2), np.array([3., -20.])):
        shift, turn = components(x+origin, y+origin, pivot+origin+[1., 0.])
        np.testing.assert_allclose(shift, [.4, .2], atol=1e-14)
        np.testing.assert_allclose(turn, [-1., 1.], atol=1e-14)


def test_identity_separates_tray_failure_from_export():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for field, n in (("global_fit", 35), ("tray_fit", 8)):
        fit = report[field]
        assert len(fit["visible"]) == n and report["target"] not in fit["visible"]
        assert fit["source"] == fit["mixed"] == fit["visual"]
    assert report["global_fit"]["source"]["gap_um"] > 0 > report["tray_fit"]["source"]["gap_um"]


def test_global_components_recover_exchange_witness():
    report = json.loads((ROOT/"workcell-fit-components-v1.json").read_bytes())
    archive = json.loads((ROOT/"workcell-centre-exchange-v1.json").read_bytes())
    for field in ("visual_sha256", "source_sha256", "collision_sha256", "target", "corrupt", "offset_xz_um"):
        assert report[field] == archive[field]
    worst = archive["visual_to_source"]["pairs"]["smallest"]
    assert worst["sites"] == report["replacements"]
    fit = report["global_fit"]
    assert fit["mixed"]["gap_um"] == pytest.approx(worst["gap_um"])
    for name in ("mixed", "visual"):
        row = fit[name]
        assert row["gap_um"] < 0 < min(row["new_shift_source_turn_gap_um"], row["source_shift_new_turn_gap_um"])
    assert report["replacements"][1] not in report["tray_fit"]["visible"]
