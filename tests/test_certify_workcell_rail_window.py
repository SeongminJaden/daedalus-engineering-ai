import numpy as np
import pytest

from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.certify_workcell_rail_window import certify, compare
from scripts.prepare_complex_workcell_motion import build


def test_stationary_and_crossing_surface_bounds():
    fixed = np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
    moving = fixed + [0,0,.004]
    tree = SurfaceTree(fixed)
    still = ("static",[0],[[0,0,0]])
    result = certify(tree, moving, still, 0., 1.)
    assert result["status"] == "bounded_above_threshold"
    assert result["lower_mm"] == pytest.approx(4., abs=1e-6)
    crossing = ("linear",[0,1],[[0,0,0],[0,0,-.008]])
    assert certify(tree,moving,crossing,0.,1.)["status"] == "below_threshold"
    assert certify(tree,moving,crossing,0.,1.,max_samples=1)["status"] == "below_threshold"
    fast = ("linear",[0,1],[[0,0,0],[.1,0,0]])
    assert certify(tree,moving,fast,0.,1.,max_samples=1)["status"] == "unresolved"


def test_budget_and_invalid_window():
    class Constant:
        def gap(self, _):
            return dict(status="measured",gap_mm=4.)
    moving = np.zeros((1,3,3))
    track = ("linear",[0,1],[[0,0,0],[.1,0,0]])
    assert certify(Constant(),moving,track,0.,1.,max_samples=1)["status"] == "unresolved"
    assert certify(Constant(),moving,None,0.,1.)["status"] == "unresolved"
    with pytest.raises(ValueError):
        certify(Constant(),moving,track,1.,0.)


def test_registered_dwell_and_frozen_controls():
    source, frozen = build()
    a,b = compare(source),compare(frozen)
    assert all(r["status"] == "bounded_above_threshold" and r["lower_mm"] > 3.99 for r in a["rows"])
    assert all(r["status"] == "below_threshold" for r in b["rows"])
