import numpy as np
import pytest

from scripts.workcell_stereo_pixels import PLANE, isolate, pixel_counts


def test_pixel_integration_and_half_brightness_ties():
    mask=np.ones((40,40),bool)
    counts=pixel_counts(mask,8)
    assert counts[0]==25 and counts[2]==30 and counts[10]==32
    assert pixel_counts(~mask,8)==[0]*16
    with pytest.raises(ValueError):
        pixel_counts(mask,7)


def test_blocker_identity_survives_background_removal():
    grid=np.linspace(-.01,.01,5)
    face=np.array([[[-.02,PLANE+.5,-.02],[.02,PLANE+.5,-.02],[0,PLANE+.5,.02]]])
    camera=np.array([0.,PLANE+1.,0.])
    mask,parts=isolate({"wire":face,"behind":face-[0,.6,0],"other":face+[1,0,0]},camera,grid,grid)
    assert list(parts)==["wire"] and not mask[2,2]
    np.testing.assert_array_equal(mask,parts["wire"])
