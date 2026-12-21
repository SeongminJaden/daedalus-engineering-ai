import json
import numpy as np

from scripts.workcell_ring_center import ROOT
from scripts.workcell_tray_calibration import references, study


def test_translation_cancels_but_probe_shift_survives():
    sites = np.tile([12., -2.], (9,1))
    sites[1::2] += [5., -4.]
    refs = references(sites)
    np.testing.assert_array_equal(refs["edge_probe"], [5., -4.])
    np.testing.assert_array_equal(refs["same_sites"], [0., 0.])
    np.testing.assert_array_equal(refs["raw"], [12., -2.])


def test_known_registration_is_optimistic():
    data = study()
    assert data == json.loads((ROOT/"workcell-tray-calibration-400.json").read_bytes())
    for row in data["rows"]:
        scores = row["scores"]
        assert scores["same_sites"]["rigid"] == 256
        assert scores["same_sites"]["slip"] == scores["edge_probe"]["slip"] == 0
        assert scores["edge_probe"]["rigid"] == (256 if row["tray"] in (0,2) else 0)
        if row["tray"] == 3:
            assert scores["raw"]["min_rigid_distance_um"] > 17
