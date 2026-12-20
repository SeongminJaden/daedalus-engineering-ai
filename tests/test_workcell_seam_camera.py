import json

import numpy as np

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_camera import changed, study


def test_world_composition_loses_the_patch_but_local_projection_recovers_it():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-camera-v1.json").read_bytes())
    pairs = json.loads((ROOT / "workcell-seam-translation-v1.json").read_bytes())
    assert report["reference_changes"] == 8 * 40
    for row in report["results"]:
        pair = next(p for p in pairs["results"] if p["x_origin_m"] == row["origin_m"])
        assert row["pair_sha256"] == [pair["control_sha256"], pair["shifted_sha256"]]
        assert row["changed_pixels"] == report["reference_changes"] - row["missed"] + row["spurious"]
        if row["mode"] == "relative32":
            assert row["missed"] == row["spurious"] == 0
            assert row["depth_disagreements"] == [0, 0]
        elif row["origin_m"] == 4096:
            assert row["missed"] == 320 and row["changed_pixels"] == 0
        else:
            assert row["missed"] > 300 and row["spurious"] > 500


def test_visibility_changes_and_depth_threshold():
    a = np.array([-np.inf, -np.inf, 0, 0, 0])
    b = np.array([-np.inf, 0, -np.inf, 1e-6, 2e-6])
    assert changed(a, b).tolist() == [False, True, True, False, True]
