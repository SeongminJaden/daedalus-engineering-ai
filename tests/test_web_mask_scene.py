import numpy as np
import pytest

from scripts.screen_web_mask_scene import audit, blockers


def test_depth_clipping():
    triangles = np.array([[[0.,0.,0.],[1.,0.,0.],[0.,0.,1.]]])
    rays = np.array([[.2,.2],[.9,.9]])
    assert blockers(triangles,rays,1,-1,1)[0].tolist() == [True,False]
    assert not blockers(triangles,rays,1,1,2)[0].any()
    with pytest.raises(ValueError):
        blockers(triangles,rays,1,2,1)


def test_scene_visibility_accounting():
    for row in audit()["views"].values():
        assert row["through_mask_blocked_by_other"] + row["virtual_plane_reached"] == row["through_target_mask"]
