import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_pin import AXES, solve, study


def test_bore_limits_exact_center_fit():
    normals = np.vstack((np.eye(2), -np.eye(2)))
    midpoints = AXES @ [.125, 0.]
    shift, gap, peak = solve(midpoints, normals, np.full(4, .017))
    assert shift[0] == pytest.approx(.016)
    assert gap == pytest.approx(.001)
    assert peak == pytest.approx(.109)
    with pytest.raises(ValueError):
        solve(midpoints, normals, np.zeros(4))


def test_paired_commands_and_verified_pin_sweeps():
    data = study()
    archived = json.loads((ROOT/"workcell-web-400-jaw-pin.json").read_bytes())
    assert data["parent_sha256"] == archived["parent_sha256"]
    assert len(data["rows"]) == 72
    for row, saved in zip(data["rows"], archived["rows"], strict=True):
        assert row["name"] == saved["name"] and row["jaws"] == saved["jaws"]
        assert row["shared_mm"] == pytest.approx(saved["shared_mm"], abs=1e-7)
        assert row["pin_gap_um"] >= 1
    assert sum(r["shared_pass"] for r in data["rows"] if r["jaws"] == "source") == 36
    returned = [r for r in data["rows"] if r["jaws"] == "export"]
    assert sum(r["free_mm"] <= .1 for r in returned) == 33
    assert sum(r["shared_pass"] for r in returned) == 20
