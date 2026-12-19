import json

import numpy as np
import pytest

from scripts.workcell_corner_bound import ROOT, fit, study


def test_translation_cancels_and_tangent_disks_attain_bound():
    corners = np.array([[-3.,-4.],[3.,-4.],[-3.,4.],[3.,4.]])
    identity,span = fit(corners,corners+17.)
    np.testing.assert_allclose(identity,np.eye(2))
    assert span == pytest.approx(10.)
    theta = np.arcsin(2/span)
    c,s = np.cos(theta),np.sin(theta)
    rotation = np.array([[c,s],[-s,c]])
    changed = c*corners@rotation
    np.testing.assert_allclose(np.linalg.norm(changed-corners,axis=1),1.)
    np.testing.assert_allclose(fit(corners,changed+17.)[0],rotation)
    with pytest.raises(ValueError):
        fit(corners,corners*0)


def test_source_control_and_matched_archive():
    assert not study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)["cases"]
    report = json.loads((ROOT/"workcell-corner-bound-v1.json").read_bytes())
    alternate = json.loads((ROOT/"workcell-alternate-bound-v1.json").read_bytes())
    assert report["visual_sha256"] == alternate["visual_sha256"]
    assert len(report["cases"])==14
    for row,ref in zip(report["cases"],alternate["cases"],strict=True):
        assert row["witness_index"]==ref["witness_index"]
        assert all(x["tray_clear"] for x in row["source"])
        gaps = np.array([r["margins_um"] for r in row["visual"]])
        assert np.all(np.diff(gaps,axis=0)<=1e-9)
        assert (gaps[-1].min()>0)==(row["tray"]=="3")
        assert not ref["visual"][-1]["tray_clear"]


def test_dot_cross_rotation_matches_proper_svd_fit():
    rng = np.random.default_rng(4)
    for _ in range(50):
        x = rng.normal(size=(4,2))
        y = x+rng.normal(size=(4,2))*.15
        u,_,vt = np.linalg.svd((x-x.mean(0)).T@(y-y.mean(0)))
        rotation = u@np.diag([1,np.linalg.det(u@vt)])@vt
        np.testing.assert_allclose(fit(x,y)[0],rotation,atol=1e-12)
