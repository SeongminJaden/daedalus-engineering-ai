import numpy as np
import pytest

from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.bracket_workcell_clearance_transition import bracket, compare
from scripts.prepare_complex_workcell_motion import build


def test_directed_crossing_and_budget():
    fixed=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
    moving=fixed+[0,0,.004]
    track=("linear",[0,1],[[0,0,-.004],[0,0,0]])
    tree=SurfaceTree(fixed)
    r=bracket(tree,moving,track,1.,0.)
    assert r["status"]=="bracketed_first_below"
    assert r["witness_gap_mm"]<1
    assert r["witness_time_s"]<=.25<=r["safe_prefix_end_s"]
    assert r["bracket_width_s"]<=.002
    assert bracket(tree,moving,track,0.,1.)["status"]=="already_below"
    assert bracket(tree,moving,track,1.,0.,max_samples=2)["status"]=="unresolved"


def test_clear_and_invalid_windows():
    fixed=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
    tree=SurfaceTree(fixed)
    moving=fixed+[0,0,.004]
    still=("static",[0],[[0,0,0]])
    assert bracket(tree,moving,still,0.,1.)["status"]=="clear_entire_window"
    with pytest.raises(ValueError):
        bracket(tree,moving,still,0.,0.)


def test_registered_reverse_lift_controls():
    source,frozen=build()
    a,b=compare(source),compare(frozen)
    assert all(r["status"]=="bracketed_first_below" for r in a["rows"])
    assert all(r["status"]=="already_below" for r in b["rows"])
    assert all(r["bracket_width_s"]<=.002 for r in a["rows"])
