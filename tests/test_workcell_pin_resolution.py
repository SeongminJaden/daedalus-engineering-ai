import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_pin_resolution import capacity, study


def test_clearance_floor():
    axes = np.vstack((np.eye(2), -np.eye(2)))
    limit, p = capacity(axes, np.full(4, 15.), np.array([[2, 0], [0, 0]]))
    assert limit == 14 and not p.any()


def test_source_resolution():
    d = study()
    archived = json.loads((ROOT/"workcell-web-400-pin-resolution.json").read_bytes())
    assert len(d["sites"]) == 36 and len(d["origins_um"]) == 25
    assert sum(len(r["coarse_failed"]) for r in d["sites"].values()) == 567
    for name, r in d["sites"].items():
        fine = np.array(r["fine_um"])
        np.testing.assert_allclose(fine, archived["sites"][name]["fine_um"], atol=1e-9, rtol=0)
        assert np.all(fine >= r["coarse_um"])
        assert fine.max() <= r["continuous_um"]+1e-7
        assert fine.min() >= r["fine_all_phase_lower_um"] > 14
        assert fine.argmin() == r["witness_origin_index"]
