import json
import math

import numpy as np
import pytest

from scripts.workcell_fiducial_budget import displacement_bound, limits, study
from scripts.workcell_ring_center import ROOT


def test_tangent_and_degenerate_pair():
    for span in (.07, .14):
        yaw, delta = limits(span, 5e-6)
        baseline = [span, 0] + 2*delta
        assert math.atan2(*baseline[::-1]) == pytest.approx(yaw)
        assert np.linalg.norm(delta) == pytest.approx(5e-6)
    with pytest.raises(ValueError):
        limits(.01,.005)


def test_coupled_bound_against_direct_planar_transforms():
    angles = np.linspace(-np.pi,np.pi,128,endpoint=False)
    errors = 5e-6*np.exp(1j*angles)
    for span in (.07,.14):
        midpoint = (errors[:,None]+errors)/2
        direction = span + errors[:,None]-errors
        rotation = direction/abs(direction)
        for arm in (0j, .07j, .07+.07j, -.07+.07j):
            actual = abs(midpoint + (rotation-1)*arm)
            assert actual.max() <= displacement_bound(span,5e-6,abs(arm))+1e-15


def test_archived_tray_bounds():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-fiducial-budget-400.json").read_bytes())
    short, long = doc["cases"]
    assert not short["meets_yaw_limit"] and long["meets_yaw_limit"]
    assert sum(r["lower_um"]<=0 for r in short["rows"]) == 16
    for case in (short,long):
        assert len({r["name"] for r in case["rows"]}) == 36
        assert all(0 < r["coupled_lower_um"] <= r["tangent_um"] for r in case["rows"])
