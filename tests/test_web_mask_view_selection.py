import numpy as np
import pytest

from scripts.screen_web_mask_view_selection import frame, screen


def test_camera_frame_is_orthonormal():
    for direction in ([1,0,0],[0,-1,0],[1,2,3]):
        basis = frame(direction)
        assert np.allclose(basis.T @ basis,np.eye(3))
        assert np.linalg.det(basis) > .999
    with pytest.raises(ValueError):
        frame([0,0,0])


def test_opaque_foreground_blocks_a_masked_target():
    target = np.array([[[0.,0.,0.],[0.,1.,0.],[0.,0.,1.]]])
    uv = np.zeros((1,3,2))
    alpha = np.zeros((1,1))
    blocker = target.reshape(3,3)+[.1,0,0]
    parts = {"target":(target.reshape(3,3),[[0,1,2]]),"blocker":(blocker,np.array([[0,1,2]]))}
    row = screen(target,uv,alpha,.5,1.,parts,"target",[1,0,0],8)
    assert row["through_target_mask"] > 0
    assert row["blocked_by_scene"] == 0
    parts["blocker"] = (target.reshape(3,3)-[.05,0,0],np.array([[0,1,2]]))
    row = screen(target,uv,alpha,.5,1.,parts,"target",[1,0,0],8)
    assert row["blocked_by_scene"] == row["through_target_mask"]
