import json

import numpy as np
import pytest

from scripts.workcell_command_witness import ROOT, marker_offsets, maximizing_angle, study


def test_interior_rotation_and_tangent_offsets():
    v = np.array([100.,0.])
    theta = maximizing_angle(v,np.array([1.,.01]),.1)
    assert theta == pytest.approx(np.arctan(.01))
    for sign in (-1,1):
        offsets = marker_offsets(v,sign*np.arcsin(.1))
        np.testing.assert_allclose(np.linalg.norm(offsets,axis=1),5.)
        w = v+offsets[1]-offsets[0]
        assert np.arctan2(w[1],w[0]) == pytest.approx(sign*np.arcsin(.1))


def test_identity_and_archived_witnesses():
    control = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert len(control["records"]) == 40
    assert all(x["replayed_um"]>0 for x in control["records"])
    archive = json.loads((ROOT/"workcell-command-witness-v1.json").read_bytes())
    bounds = json.loads((ROOT/"workcell-command-bound-v1.json").read_bytes())
    case, = (c for c in bounds["cases"] if c["scene"]=="visual" and c["error_um"]==5)
    assert archive["visual_sha256"] == bounds["visual_sha256"]
    rows = archive["records"]
    assert len(rows)==40
    assert sum(r["translation_only_min_um"]>0>=r["replayed_um"] for r in rows)==8
    for r in rows:
        target = (1,3,4,5,7).index(r["target"])
        diagonal = ([0,8],[2,6]).index(r["markers"])
        margin = case["margins_um"][r["tray"]][target][diagonal]
        assert r["replayed_um"] == pytest.approx(margin,abs=1e-7)
        assert np.linalg.norm(r["marker_offsets_um"],axis=1).max()<=5+1e-8
        assert np.linalg.norm(r["translation_um"])<=5+1e-8
