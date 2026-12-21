from collections import Counter
import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_grid import PINS, choose, study


def test_independent_disks_and_center_tie_break():
    gaps = 17-np.linalg.norm(PINS, axis=1)
    row = choose(np.zeros(4), gaps, 5)
    assert row["jaw_um"] == row["pin_um"] == [0, 0]
    assert row["worst_shift_um"] == 10
    assert choose(np.zeros(4), gaps, 17)["status"] == "no_pin"
    assert choose(np.full(4, 300.), gaps, 0)["status"] == "no_jaw"


def test_grid_replay_and_travel_screen():
    data = study()
    saved = json.loads((ROOT/"workcell-web-400-jaw-grid.json").read_bytes())
    assert data == saved
    assert len(data["rows"]) == 216
    for error, passes in ((0, 32), (2, 30), (5, 29)):
        rows = [r for r in data["rows"] if r["error_um"] == error]
        assert all(r["shift_um"] == 0 for r in rows if r["jaws"] == "source")
        assert Counter(r["status"] for r in rows if r["jaws"] == "export") == {
            "pass": passes, "no_jaw": 3, "travel_limit": 33-passes}
        for r in rows:
            if "pin_um" in r:
                assert r["jaw_peak_um"] <= 100 and r["pin_gap_um"] >= 1
                shift = np.linalg.norm(np.subtract(r["pin_um"], r["jaw_um"]))
                assert r["worst_shift_um"] == shift+2*error
                assert (r["status"] == "pass") == bool(shift+2*error <= 80)
