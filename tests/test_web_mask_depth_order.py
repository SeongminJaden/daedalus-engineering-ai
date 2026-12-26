import numpy as np
import pytest

from scripts.screen_web_mask_scene import first_depths
from scripts.screen_web_mask_depth_order import audit, depth_order


def test_first_depths_selects_nearest_triangle():
    triangle = np.array([[0.,0.,1.],[1.,0.,1.],[0.,1.,1.]])
    depths, count = first_depths(np.array([triangle,triangle+[0,0,1]]),
                                 [[.1,.1],[.9,.9]],2,0,3)
    assert count == 2
    assert depths[0] == 1 and np.isinf(depths[1])


def test_owner_ties_and_misses_are_not_attributed():
    result = depth_order({"a":[1,1,np.inf,2], "b":[2,1,np.inf,1]},4)
    assert result["first_owner"] == {"a":1,"b":1}
    assert result["ambiguous"] == 1 and result["unblocked"] == 1
    with pytest.raises(ValueError):
        depth_order({"a":[float("nan")]},1)


def test_scene_depth_order_accounts_for_mask_rays():
    views = audit()["views"]
    for v in views.values():
        assert sum(v["first_owner"].values())+v["ambiguous"]+v["unblocked"] == v["through_target_mask"]
    assert views["side"]["through_target_mask"] == 192
    assert views["side"]["unblocked"] == 0
