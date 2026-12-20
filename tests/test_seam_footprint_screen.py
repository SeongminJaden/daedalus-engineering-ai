import json

import numpy as np

from scripts.seam_footprint_screen import ROOT, occupancy, study


def test_extent_winding_and_boundary():
    tri = np.array([[0.,0.],[1.,0.],[0.,1.]])
    rays = np.array([[[.1,.1],[.5,.5],[.8,.8],[-1.,0.]]])
    assert occupancy(tri,rays) == occupancy(tri[::-1],rays) == .5
    assert occupancy(tri+2,rays) == 0
    assert occupancy(tri*0,rays) == 0


def test_footprint_removes_extras_and_keeps_midpoint_alarms():
    d = study()
    assert d == json.loads((ROOT/"workcell-seam-footprint-screen-v1.json").read_bytes())
    assert [c["fraction"] for c in d["cases"]] == [.5,.25,.75]
    for c in d["cases"]:
        assert c["depth_valid"] == 40 and c["strip_flags"] == 2
        assert c["missed"] == c["extra"] == 0
        assert c["refined_flags"] == (2 if c["fraction"] == .5 else 0)
        for r in c["results"]:
            assert r["strip_flag"] == (r["triangle_peak"] is not None)
            if r["strip_flag"] and r["observed"] != "invalid_depth":
                assert r["triangle_peak"] >= r["measured_peak"]
