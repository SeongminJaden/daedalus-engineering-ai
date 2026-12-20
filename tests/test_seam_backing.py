import json

import numpy as np
import pytest

from scripts.seam_backing import ROOT, peak, study


def test_partial_pixel_and_inclusive_gate():
    edges = np.array([[[0.,0.],[0.,1.]],[[1.,0.],[1.,1.]]])
    rays = np.array([[[.5,.25],[.5,.75]]])
    bounds = [[0.,1.,0.],[1.,2.,.5]]
    assert peak(edges,rays,bounds,1.) == .5
    assert peak(edges,rays,bounds,.99) == 1.
    with pytest.raises(ValueError):
        peak(edges,rays,bounds[::-1],1.)


def test_backing_depth_sweep():
    report = study()
    assert report == json.loads((ROOT/"workcell-seam-backing-v1.json").read_bytes())
    deep, shallow = json.loads((ROOT/"workcell-seam-jaw-validation-v1.json").read_bytes())["cases"]
    cases = report["cases"]
    for original,case in ((deep,cases[-1]),(shallow,cases[0])):
        assert set(original["files"].values()) == set(case["files"])
    counts = []
    for c in cases:
        observed = np.array([r["observed"] for r in c["results"]])
        np.testing.assert_array_equal(observed,[r["predicted"] for r in c["results"]])
        counts.append((observed >= report["threshold"]).sum())
    assert counts == [0,20,20,20,28,28]
