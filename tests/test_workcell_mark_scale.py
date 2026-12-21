import json

import numpy as np
import pytest

from scripts.workcell_mark_scale import calibrate, study
from scripts.workcell_ring_center import ROOT, CONTACT_SHA256, load, read, approach


def test_off_axis_translation_and_known_baseline():
    zero = np.zeros((1,2,2))
    for ppm in (-1000,1000):
        fixed = calibrate(zero,140000,[0,15000],ppm,False)
        np.testing.assert_allclose(fixed.mean(axis=1),[[0,ppm*.015]])
        np.testing.assert_allclose(calibrate(zero,140000,[0,15000],ppm,True),0,atol=1e-10)
    with pytest.raises(ValueError):
        calibrate(zero,0,[0,0],0,True)


def test_contact_counts_and_triangle_witnesses():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-mark-scale-400.json").read_bytes())
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    scene = load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"]))
    mesh = next(iter(scene.geometry.values()))
    assert [r["contacts"] for r in doc["cases"] if not r["estimate_scale"]] == [1552,0,1452,40,0,12]
    for r in doc["cases"]:
        if r["estimate_scale"]:
            assert r["contacts"] == 0
        assert (approach(mesh,np.array(r["offset_m"])) is None) == (r["worst_gap_um"]>0)
