import json

import numpy as np

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_roll import ANGLES, BASE_LAYOUTS, LAYOUTS, rays, study


def test_roll_preserves_budget_and_ray_spacing():
    for offsets in LAYOUTS.values():
        original = rays(offsets, 0)
        for angle in ANGLES:
            rotated = rays(offsets, angle)
            assert np.unique(rotated, axis=0).shape == (32, 2)
            np.testing.assert_allclose(rotated @ rotated.T, original @ original.T, atol=1e-24)


def test_zero_roll_replays_previous_counts_and_quarter_turn_reverses_direction():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-roll-v1.json").read_bytes())
    original = json.loads((ROOT / "workcell-seam-interlace-v1.json").read_bytes())
    assert report["source_sha256"] == original["source_sha256"]
    rows = {(r["roll_deg"], r["layout"]): r for r in report["results"]}
    assert len(rows) == 16
    for name in BASE_LAYOUTS:
        assert rows[0, name]["hits"] == [r["reference_hits"] for r in original["results"] if r["layout"] == name]
    assert [rows[0, k]["detections"] for k in BASE_LAYOUTS] == [4, 8, 2]
    assert [rows[90, k]["detections"] for k in BASE_LAYOUTS] == [4, 2, 8]
    offsets = LAYOUTS["stratified"]
    assert all(len(set(axis)) == 4 for axis in zip(*offsets))
    assert [rows[a, "stratified"]["detections"] for a in ANGLES] == [8] * 4
