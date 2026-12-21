import json

import numpy as np
import pytest

from scripts.workcell_diagonal_correction import ROOT, STEP_UM, radial_limit, study


def test_radial_limit_at_corner_and_zero_clearance():
    normals = np.vstack((np.eye(2), -np.eye(2)))
    support = np.full(4, 2.)
    assert radial_limit(np.array([2., 2.]), normals, support, 1.) == pytest.approx(np.sqrt(2))
    assert radial_limit(np.zeros(2), normals, support, 1.) == 0.
    with pytest.raises(ValueError):
        radial_limit(np.zeros(2), normals, support, 2.)


def test_smallest_clear_command_with_contact_witness():
    result = study()
    assert result == json.loads((ROOT / "workcell-diagonal-correction-v1.json").read_bytes())
    assert len(result["rows"]) == 32
    for row in result["rows"]:
        if abs(row["signed_distance_um"]) < 17:
            assert row["first_clear_um"] == 0 and row["previous_contact_mm"] is None
        else:
            assert row["previous_contact_mm"] is not None
            assert 0 < row["first_clear_um"] - row["boundary_um"] <= STEP_UM
            assert 0 <= row["excess_over_penetration_um"] < .001
