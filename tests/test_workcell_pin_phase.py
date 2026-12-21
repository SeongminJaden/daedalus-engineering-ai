import json

import numpy as np
import pytest

from scripts.workcell_pin_phase import ROOT, PHASES, compare, grids, study


def test_phases_stay_inside_each_cell():
    samples = grids().reshape(9, 4, 25, 2)
    delta = (samples - samples[4])*1e6
    assert np.max(abs(delta)) < 10
    np.testing.assert_allclose(delta[:, 0, 0], PHASES, atol=1e-9)
    with pytest.raises(ValueError, match="Incomplete"):
        compare((np.array([0]), None), (np.array([np.nan]), None))


def test_only_centered_shared_control_changes_ownership():
    result = study((ROOT / "complex-workcell-001.glb").read_bytes())
    archive = json.loads((ROOT / "workcell-pin-phase-400.json").read_bytes())
    assert result["views"]["shared"] == archive["views"]["shared"]
    assert all(not r["failed_pixels"] for r in result["views"]["candidate"]["rows"])
    rows = result["views"]["shared"]["rows"]
    assert [r["phase_xz_um"] for r in rows if r["failed_pixels"]] == [[0, 0]]
    center = rows[4]
    assert (center["floor_to_rim"], center["rim_to_floor"]) == (12, 24)
    assert center["failed_pixels"] == 36 and len(center["flagged_sites"]) == 28
    assert center["failed_with_same_labels"] == 0
    assert all(len(r["flagged_sites"]) == 36 for r in archive["views"]["candidate"]["rows"])
