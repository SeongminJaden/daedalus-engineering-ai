import json

import numpy as np

from scripts import workcell_bore_intercepts as model


def test_visible_does_not_imply_inside_pin():
    xz = np.zeros((3,2))
    depths = np.array([.1,.4,1.])
    r = model.describe(depths,np.array([.01,0.,-.001]),xz)
    assert r["first"]["depth_mm"] == .1 and r["first_inside_pin"]["depth_mm"] == 1.
    assert r["depth_bins_mm"][:3] == [0,2,1]
    assert model.describe(depths,np.zeros(3),xz)["first_inside_pin"] is None


def test_sweep_bounds_sampled_contact():
    data = json.loads((model.pixels.labels.ROOT/"workcell-bore-intercepts-v1.json").read_text())
    edge = model.pixels.archive("workcell-bushing-edge-v1.json",model.PARENT)
    pin = model.pixels.archive("workcell-pin-visibility-400.json",model.PIN)
    r = data["intercepts"]
    assert r["count"]==edge["rows"][-1]["gained"]==sum(r["depth_bins_mm"])
    assert 0<r["inside_pin"]<r["count"]
    assert abs(data["projected_gap_mm"]*1000-pin["gaps_um"][model.SITE])<1e-7
    assert data["projected_gap_mm"]<=r["deepest_radial_intrusion"]["gap_mm"]<0
    lo,hi = data["first_contact_mm"]
    assert 0<lo<hi<r["first_inside_pin"]["depth_mm"] and hi-lo<=1e-5
