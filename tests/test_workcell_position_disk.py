import json

import numpy as np
import pytest

from scripts.workcell_position_disk import ERROR_UM, ROOT, margin, study


def test_limiting_normal_in_square():
    normals = np.vstack([np.eye(2), -np.eye(2)])
    offset = np.array([.2, -.75])
    disk, direction = margin(offset, normals, np.ones(4), .1)
    assert disk == pytest.approx(150000)
    np.testing.assert_array_equal(direction, [0, -1])
    assert margin(offset + disk*1e-6*direction, normals, np.ones(4), .1)[0] == pytest.approx(0, abs=1e-9)


def test_error_disk_witnesses_and_first_safe_command():
    report = study()
    assert report == json.loads((ROOT / "workcell-position-disk-v1.json").read_bytes())
    rows = report["rows"]
    assert len(rows) == 32
    assert sum(r["disk_limit_um"] > ERROR_UM for r in rows) == 10
    assert sum(r["command_um"] == 0 and r["robust_command_um"] > 0 for r in rows) == 6
    for row in rows:
        assert row["robust_disk_limit_um"] > ERROR_UM
        assert row["robust_command_um"] >= row["command_um"]
        assert row["outside_contact_mm"] is not None
        assert bool(row["previous_worst_contact_mm"]) == (row["robust_command_um"] > 0)
