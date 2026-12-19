import json

import numpy as np
import pytest

from scripts.workcell_command_bound import ROOT, projection, study
from scripts.workcell_marker_pair import estimate


def test_tangent_marker_motion_attains_bound_and_common_shift_cancels():
    pair = np.array([[0.,0.],[100.,0.]])
    normals = np.array([[0.,1.],[0.,-1.]])
    lever = np.array([30.,0.])
    limit = projection(lever,normals,100.,5.)
    np.testing.assert_allclose(limit,[3.,3.])
    for sign in (-1,1):
        delta = np.array([-1.,sign*np.sqrt(99.)])/2
        measured = pair + [-delta,delta]
        for shift in (0.,17.):
            cmd = estimate(pair,measured+shift,lever)-estimate(pair,measured+shift,np.zeros(2))
            assert cmd[1] == pytest.approx(sign*3.)
    with pytest.raises(ValueError):
        projection(lever,normals,10.,5.)


def test_identity_and_nested_clearance():
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    saved = json.loads((ROOT/"workcell-command-bound-v1.json").read_bytes())
    for a,b,c in zip(live["cases"][:6],live["cases"][6:],saved["cases"][:6],strict=True):
        assert a == dict(b,scene="source") == c
    for rows in (saved["cases"][:6],saved["cases"][6:]):
        gaps = np.array([list(r["margins_um"].values()) for r in rows])
        assert np.all(np.diff(gaps,axis=0)<=1e-9)
        for r in rows:
            assert r["both"]+r["conflict"]+r["neither"] == 20
    assert [r["both"] for r in saved["cases"][6:]] == [10,8,6,4,4,4]
