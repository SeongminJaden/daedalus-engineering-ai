import numpy as np

from scripts.workcell_stereo import PLANE, visible
from scripts.workcell_stereo_grid import integrate, scan
from scripts.workcell_stereo_pixels import pixel_counts


def test_scan_matches_projection_with_overlap_and_duplicate_samples():
    camera=np.array([0.,PLANE+1,0.])
    uv=np.array([[[-1.,-.7],[.3,.85],[.8,-.4]],
                 [[-.8,.1],[.4,.28],[-.45,-.8]]])
    tri=np.empty((2,3,3))
    tri[:,:,[0,2]]=uv/2
    tri[:,:,1]=PLANE+.5
    axis=np.sort(np.r_[np.linspace(-1.1,1.1,35),.05,.05])
    expected=visible(tri,camera,axis,axis)
    np.testing.assert_array_equal(scan(uv[:,::-1],axis,axis),expected)
    assert scan(uv[:0],axis,axis).all()


def test_integral_counts_match_original_threshold_and_phase_order():
    for n in (8,16):
        masks=np.random.default_rng(400).random((12,5*n,5*n))>.5
        np.testing.assert_array_equal(integrate(masks,n),[pixel_counts(m,n) for m in masks])
