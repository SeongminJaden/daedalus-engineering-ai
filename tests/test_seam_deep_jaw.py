import json

import numpy as np
import pytest

from scripts import seam_deep_jaw as study


def test_opening_exact_zero_and_fraction():
    pixel = np.array([[[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]]])
    edges = np.array([[[0.,-2.],[0.,2.]],[[0.,-2.],[0.,2.]]])
    assert study.opening(edges,pixel)[0] == 0
    edges[1,:,0] = .5
    assert study.opening(edges,pixel)[0] == .25
    with pytest.raises(ValueError):
        study.opening(edges,pixel+[0,2])


def test_registered_positive_and_negative_controls():
    report = study.study()
    archive = json.loads((study.density.ROOT/"workcell-seam-deep-jaw-v1.json").read_bytes())
    assert len(report["views"]) == 75
    assert len({report["reference_sha256"],*(r["mesh_sha256"] for r in report["results"])}) == 5
    for r,a,counts in zip(report["results"],archive["results"],
                          ([0,0,0],[25,25,25],[0,25,25],[25,25,0]),strict=True):
        exact = np.array(r.pop("continuous"))
        np.testing.assert_allclose(exact,a.pop("continuous"),atol=1e-12,rtol=0.)
        assert r.pop("minimum_margin") == pytest.approx(a.pop("minimum_margin"),abs=1e-12,rel=0.)
        sampled = np.array(r["sampled"])
        assert np.all((exact >= .25) == (sampled >= .25))
        assert (exact >= .25).reshape(3,25).sum(axis=1).tolist() == counts
        assert abs(exact-sampled).max() < .011
    assert report == archive
