import json

import numpy as np
import pytest

from scripts.seam_density import ROOT, area, clip, continuous, study


def test_continuous_pixel_clipping():
    pixel = np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    edges = np.array([[[0.,-2.],[0.,2.]],[[1.,-2.],[1.,2.]]])
    plate = np.array([[-2.,3.,-2.],[2.,1.,2.]])
    # The gate at depth 1.75 cuts the pixel at x=0.5.
    assert continuous(edges,plate,1.75,pixel[None]) == .25
    assert area(clip(list(pixel),np.array([1.,1.]),0.)) == 2.
    assert area(clip(list(pixel),np.array([1.,0.]),-3.)) == 0.
    with pytest.raises(ValueError):
        continuous(edges,plate,4.,pixel[None])


def test_density_stability_and_error():
    report = study()
    archive = json.loads((ROOT/"workcell-seam-density-v1.json").read_bytes())
    rows = report["results"]
    assert len(rows) == 96
    peaks = np.array([r["peaks"] for r in rows])
    exact = np.array([r["continuous"] for r in rows])
    hits = exact >= report["threshold"]
    assert hits.sum() == 7
    assert np.all((peaks >= report["threshold"]) == hits[:,None])
    np.testing.assert_allclose(exact[hits],.25038798348846,atol=1e-12,rtol=0.)
    assert (peaks[hits,report["sides"].index(16)] == .25).all()
    assert abs(peaks[:,-1]-exact).max() < .00056
    for actual,expected in zip(rows,archive["results"],strict=True):
        assert actual.pop("continuous") == pytest.approx(expected.pop("continuous"),abs=1e-12,rel=0.)
    assert report == archive
