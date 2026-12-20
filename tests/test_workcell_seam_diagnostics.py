from hashlib import sha256
import json

import numpy as np
import pytest

from scripts.workcell_seam_diagnostics import ROOT, controls_for_edges, strip_area, study


def test_local_bundle_has_four_views_and_six_verified_files(tmp_path):
    target = tmp_path / "controls"
    report = study(target)
    assert report == json.loads((ROOT / "workcell-seam-diagnostics-v1.json").read_bytes())
    assert len(report["files"]) == 6
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in target.iterdir()} == report["files"]
    assert len({r["view_id"] for r in report["views"]}) == 4
    for _, face, _, normal, center in controls_for_edges():
        rows = [r for r in report["views"] if r["face"] == face]
        assert [r["selected_for"] for r in rows] == ["miss", "hit"]
        for view in rows:
            np.testing.assert_allclose(view["camera_center_xz_m"],
                                       center[[0, 2]] + normal * view["shift_um"]*1e-6, atol=1e-14, rtol=0)
            assert [c["detected"] for c in view["cases"]] == [False, False, True]
            assert view["cases"][0]["sampled_fraction"] == 0
            candidate = view["cases"][1 if view["selected_for"] == "miss" else 2]
            errors = abs(strip_area(normal, candidate["decoded_um"]).max(axis=1)-report["minimum_change"])
            assert errors[view["view_index"]] == errors.min()
    with pytest.raises(FileExistsError):
        study(target)
