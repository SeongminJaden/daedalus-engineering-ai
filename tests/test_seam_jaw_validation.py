import json

import numpy as np

from scripts.seam_jaw_validation import ROOT, fixture, study


def test_front_edge_identity_and_taper_after_serialization():
    mesh,edges,_ = fixture([.5,3.5],20.)
    assert len(mesh.faces) == 36
    np.testing.assert_allclose(edges[1,:,0]*1e6,[.5,3.5],rtol=1e-7)
    np.testing.assert_array_equal(edges[0,:,0],[0,0])
    np.testing.assert_array_equal(edges[0,:,1],edges[1,:,1])
    assert edges[0,0,1] < edges[0,1,1]


def test_recessed_backing_breaks_two_edge_assumption():
    report = study()
    assert report == json.loads((ROOT/"workcell-seam-jaw-validation-v1.json").read_bytes())
    deep, shallow = report["cases"]
    assert len(set(deep["files"].values()) | set(shallow["files"].values())) == 10
    assert len(deep["results"]) == len(shallow["results"]) == 48
    assert deep["largest_error"] == 0
    assert shallow["false_alarms"] == 28 and shallow["misses"] == 0
    for a,b in zip(deep["results"],shallow["results"],strict=True):
        assert a["predicted"] == b["predicted"] == a["observed"]
        assert b["observed"] == 0.
