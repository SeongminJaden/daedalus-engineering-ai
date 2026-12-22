import math
import pytest
from projects.manipulator import embodiment_forearm_endface_stock as stock


def test_center_rim_and_both_endpoints():
    a=stock.study("proximal",0,0)
    b=stock.study("distal",0,0)
    assert a["largest_diameter_at_center_m"]==b["largest_diameter_at_center_m"]==0
    assert a["center_forearm_m"][0]<b["center_forearm_m"][0]
    assert stock.study("proximal",.034,0,.002)["geometrically_contained"]
    assert not stock.study("proximal",.034,0,.00201)["geometrically_contained"]
    assert stock.clearance(.036,0,.07,.05,.002)==pytest.approx(-.001)


def test_corner_witness_and_symmetry():
    s=stock.study("proximal",0,0)
    y,z=s["maximum_witness_yz_m"]
    r=s["maximum_face_diameter_m"]/2
    assert math.hypot(y-.033,z-.023)==pytest.approx(r)
    assert .035-y==pytest.approx(r) and .025-z==pytest.approx(r)
    for a,b in ((1,1),(-1,1),(1,-1),(-1,-1)):
        assert stock.study("distal",a*y,b*z,2*r)["geometrically_contained"]
        assert not stock.study("distal",a*y,b*z,2*r+1e-7)["geometrically_contained"]


@pytest.mark.parametrize("args",[(math.nan,0,.07,.05,.002),(0,0,.07,.05,.03)])
def test_invalid_section(args):
    with pytest.raises(ValueError):
        stock.clearance(*args)
