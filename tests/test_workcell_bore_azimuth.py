import json

import numpy as np
import pytest

from scripts import workcell_bore_azimuth as model


def test_crop_clips_crossing_triangle_without_interior_vertices():
    tri = np.array([[[0.,0.,0.],[.02,0.,-.02],[.02,0.,.02]]])
    result = model.crop(tri,np.zeros(3))
    assert len(result)==2
    assert np.allclose(result.min((0,1)),[.0081,0,-.006])
    assert np.allclose(result.max((0,1)),[.0161,0,.004])
    r = model.contact(result,np.zeros(2),9.98,.001,-.001)
    assert r["depth_mm"][0]<=1<=r["depth_mm"][1]
    assert r["azimuth_deg"]==pytest.approx(0,abs=1e-8)


def test_coverage_and_sampling_sum():
    data=json.loads((model.prior.pixels.labels.ROOT/"workcell-bore-azimuth-v1.json").read_text())
    previous=model.prior.pixels.archive("workcell-bore-intercepts-v1.json",model.PARENT)
    sample=previous["intercepts"]["first_inside_pin"]["depth_mm"]
    for key in ("full","local"):
        w=data[key]
        x,z=np.subtract(np.array(w["xyz_mm"])[[0,2]],previous["source_axis_xz_mm"])
        assert np.degrees(np.arctan2(z,x))==pytest.approx(w["azimuth_deg"])
        assert np.hypot(x,z)<=previous["radius_mm"]
        assert (8.1<=w["xyz_mm"][0]-940<=16.1 and -6<=w["xyz_mm"][2]+550<=4)==(key=="local")
    lo,hi=np.add(data["coverage_delay_mm"],data["sampling_delay_mm"])
    assert lo<=sample-np.mean(data["full"]["depth_mm"])<=hi
    assert data["coverage_delay_mm"][0]>data["sampling_delay_mm"][1]>0
