import json

import numpy as np
import pytest

from scripts.seam_precision_screen import ROOT, SPLITS, checked, screen, study


def test_bound_covers_rotated_discrete_strips():
    side = 16
    grid = (np.indices((side,side)).reshape(2,-1).T+.5)/side-.5
    for angle in np.linspace(0,np.pi,33):
        n = np.array([np.sin(angle), np.cos(angle)])
        tangent = np.array([-n[1], n[0]])
        for width in (0., .021, .12, .24, .51):
            result = screen(-tangent, tangent, width*n, 1., side, .25)
            for shift in (-.21, 0., .13):
                d = grid @ n - shift
                assert np.mean((d>=0) & (d<=width)) <= result["coverage_bound"]
    with pytest.raises(ValueError, match="Collapsed"):
        screen([0,0],[0,0],[1,0],1.,side,.25)


def test_local_alarms_are_flagged_without_counting_depth_failures():
    result = study()
    assert result == json.loads((ROOT/"workcell-seam-precision-screen-v1.json").read_bytes())
    assert result["counts"] == dict(depth_valid=120, depth_invalid=24, flagged=2, extra=0, missed=0)
    prior = json.loads(checked(ROOT/"workcell-seam-split-edges-v1.json", SPLITS))
    observations = [r for c in prior["cases"] for r in c["results"]]
    for geometry, observed in zip(result["results"], observations, strict=True):
        if observed["status"] != "invalid_depth":
            assert observed["peak"] <= geometry["coverage_bound"]
        if observed["status"] == "positive_missed":
            assert not geometry["flag"]
