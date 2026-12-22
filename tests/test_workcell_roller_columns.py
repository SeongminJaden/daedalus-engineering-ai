from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_columns as columns


def test_isolate_one_bad_column():
    a = np.arange(24)*np.pi/12
    hull = 20*np.column_stack((np.cos(a), np.sin(a)))
    x = np.repeat([-8., -4., -1., 0., 1., 4., 8.], 3)
    y = np.interp(x, *columns.phase.prior.rotated(hull, 0).T)
    y[-3:] += .8
    results = list(columns.omissions(hull, x, y, {"upper_mm": .401}))
    assert [r["decision"] for r in results] == ["fail"]*6 + ["pass"]
    assert results[-1]["held_peak_mm"] == pytest.approx(.8)
    with pytest.raises(ValueError, match="three-ray"):
        list(columns.omissions(hull, x[:-1], y[:-1], {}))


def test_archived_single_column_decisions():
    root = columns.phase.prior.fit.prior.ROOT
    raw = (root / "workcell-roller-phase-bound-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-columns-v1.json").read_text())
    assert sha256(raw).hexdigest() == columns.PARENT == doc["parent_sha256"]
    expected = {12: [-8,-4,0,4,8], 13: [4,8], 17: [], 23: [-8,1,4,8]}
    for row in doc["cases"]:
        assert row["suffix_only"] == (row["roller"] == 12)
        assert [r["omitted_x_mm"] for r in row["trials"]] == [-8,-4,-1,0,1,4,8]
        passes = []
        for r in row["trials"]:
            if r["decision"] == "pass":
                assert r["upper_mm"] <= .1 < r["held_peak_mm"]
                passes.append(r["omitted_x_mm"])
            else:
                assert r["lower_mm"] > .1
        assert passes == expected[row["roller"]]
