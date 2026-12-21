from hashlib import sha256
import json

import numpy as np
import pytest
import trimesh

from scripts import workcell_pin_aperture as model


def test_finite_width_and_z_clipping():
    tri = trimesh.Trimesh(vertices=[[.001,.8,.01],[.005,.8,0],[.006,.8,-.01]],
                          faces=[[0,1,2]],process=False)
    assert model.crossing(tri,np.zeros(2),.008)==pytest.approx(-.0015)
    assert model.crossing(tri,np.zeros(2),.002)>0


def test_discrete_subrays_can_miss_overlap():
    root = model.gap.fault.tilt.prior.ROOT
    doc = json.loads((root/"workcell-pin-aperture-v1.json").read_bytes())
    assert doc["parent_sha256"]==model.PARENT==sha256((root/"workcell-pin-gap-v1.json").read_bytes()).hexdigest()
    for asset in ("source","export"):
        assert len(doc[asset])==18
        for r in doc[asset]:
            low,high = r["samples"]
            if r["width_mm"]==2:
                assert r["edge_margin_mm"]>.46 and high["roller_fraction"]==0
            if r["width_mm"]==4:
                assert not r["clear"] and high["mean_bias_mm"]>5
            if asset=="export" and r["dx_mm"]>0 and r["width_mm"]==3:
                assert not r["clear"] and low["roller_fraction"]==0
                assert high["roller_fraction"]==2/128
                assert 0.62<high["mean_bias_mm"]<.64
            assert abs(high["median_bias_mm"])<1e-8
