import json

import numpy as np
import pytest

from scripts.workcell_edge_dropout import ROOT, study, threshold


def test_analytic_chord_and_unbracketed_input():
    normals = np.array([[0.,1.]])
    radial = np.array([100.,0.])
    lo,hi,_,_ = threshold(np.array([[10.]]),radial,normals)
    expected = 200*np.sin(np.arcsin(.1)/2)
    assert lo < expected <= hi
    with pytest.raises(ValueError):
        threshold(np.array([[25.]]),radial,normals)


def test_identity_and_paired_archive():
    saved = json.loads((ROOT/"workcell-edge-dropout-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-blend-paths-v1.json").read_bytes())
    control = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    for a,b,c in zip(control["cases"][:3],control["cases"][3:],saved["cases"][:3],strict=True):
        assert a==dict(b,scene="source")==c
    for row in saved["cases"]:
        assert 0 < row["contact_limit_um"]-row["clear_limit_um"] < 1e-8
        if row["available"]=="paired":
            for sample in row["samples"]:
                previous, = (r for r in prior["cases"] if r["scene"]==row["scene"] and
                             r["edge_weight"]==1 and r["radius_um"]==5 and r["limit_um"]==sample["limit_um"])
                assert sample["minimum_um"]==pytest.approx(previous["minimum_um"],abs=1e-7)
                assert sample["clear"]==previous["clear"]
