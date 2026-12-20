import json

import numpy as np

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_sampling import camera_fixture, changed, depth, study


def test_seam_visibility_and_composition_across_phases():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-sampling-v1.json").read_bytes())
    rows = report["results"]
    assert len(rows) == 20
    assert [sum(r["reference_changes"] > 0 for r in rows if r["pitch_um"] == p)
            for p in (.25, 1, 2, 4, 8)] == [4, 4, 4, 2, 1]
    for r in rows:
        assert [n*r["pitch_um"] for n in r["resolution"]] == [32, 16]
        for check in r["checks"]:
            if check["mode"] == "subtract64":
                assert check["missed"] == check["spurious"] == 0
            if check["mode"] == "world32" and check["origin_m"] == 4096:
                assert check["missed"] == r["reference_changes"] and check["spurious"] == 0
    assert any(c["missed"] for r in rows for c in r["checks"] if c["mode"] == "relative32")


def test_full_mesh_matches_cropped_reference_at_fine_pitch():
    _, pair, faces, center = camera_fixture()
    camera = center + np.array([-.375*.25e-6, 0., 0.])
    mask = changed(*(depth(m.vertices, faces, camera, 0, "reference", pitch=.25e-6, size=(128, 64))
                     for _, m, _ in pair))
    assert mask.sum() == 511
