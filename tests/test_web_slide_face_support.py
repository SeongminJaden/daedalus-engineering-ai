import numpy as np
import pytest
from scripts import web_slide_face_support as study
from scripts.prepare_animated_slide import build


def test_public_moving_and_frozen_shapes_agree():
    a,b=map(study.measure,build())
    assert a.pop("animation_clips")==1 and b.pop("animation_clips")==0
    assert a==b and a["allowance_mm"]==pytest.approx(5)
    assert a["overlap_mm2"]==pytest.approx(600)


def test_same_bounds_and_area_can_conceal_partial_coverage():
    a,b,c,d=np.array([[0,0],[2,0],[2,2],[0,2]])
    assert np.array_equal(study.rectangle(np.array([[a,b,c],[a,c,d]])),[a,c])
    with pytest.raises(ValueError,match="diagonal"):
        study.rectangle(np.array([[a,b,c],[a,b,d]]))


def test_offset_allowance_and_first_loss():
    stop=np.array([[-5,-6],[5,6]])
    pad=np.array([[-1,-2],[2,3]])
    assert study.coverage(pad,stop)["allowance_mm"]==3
    assert study.coverage(pad+[3,0],stop)["complete"]
    assert not study.coverage(pad+[3.01,0],stop)["complete"]
