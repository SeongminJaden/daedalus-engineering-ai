import numpy as np
import pytest

from scripts.screen_label_roll_rotation_cues import anchor


def test_anchor_interpolates_and_rejects_missing_uv():
    vertices=np.array([[1.,0.,0.],[2.,0.,0.],[1.,0.,1.]])
    faces=np.array([[0,1,2]])
    uv=np.array([[0.,0.],[1.,0.],[0.,1.]])
    point, face, weights=anchor(vertices,faces,uv,[.2,.3])
    assert face==0
    assert np.allclose(weights,[.5,.2,.3])
    assert np.allclose(point,[1.2,0.,.3])
    with pytest.raises(ValueError,match="outside"):
        anchor(vertices,faces,uv,[.9,.9])
