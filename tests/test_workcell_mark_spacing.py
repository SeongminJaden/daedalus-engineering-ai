import json

import numpy as np
import pytest

from scripts.workcell_mark_spacing import calibrate, study
from scripts.workcell_ring_center import ROOT, CONTACT_SHA256, load, read, approach


def test_spacing_bias_at_fixed_midpoint():
    for actual in (139860,140140):
        for estimate in (True,False):
            err = calibrate(np.zeros((1,2,2)),140000,[0,15000],0,estimate,actual_span=actual)
            bias = 15000*(140000/actual-1) if estimate else 0.
            np.testing.assert_allclose(err.mean(axis=1),[[0,bias]],atol=1e-10)
    with pytest.raises(ValueError):
        calibrate(np.zeros((1,2,2)),140000,[0,0],0,True,actual_span=0)


def test_replay_nominal_and_extreme_spacing():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-mark-spacing-400.json").read_bytes())
    controls = json.loads((ROOT/"workcell-mark-scale-400.json").read_bytes())["cases"]
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    mesh = next(iter(load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"])).geometry.values()))
    for c in doc["cases"]:
        if c["spacing_error_um"] == 0:
            assert {**{k:v for k,v in c.items() if k!="spacing_error_um"},"scale_error_ppm":0} in controls
        assert (c["contacts"]>0) == (c["estimate_scale"] and abs(c["spacing_error_um"])==140)
        assert (approach(mesh,np.array(c["offset_m"])) is None) == (c["worst_gap_um"]>0)
