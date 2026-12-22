from types import SimpleNamespace
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_wrench_stress as w


def test_pure_resultants_against_rectangular_section():
    _,arm=w.origin.prior.arms()
    link=arm.link("forearm")
    width,height,t=.05,.07,.002
    area=width*height-(width-2*t)*(height-2*t)
    iz=(width*height**3-(width-2*t)*(height-2*t)**3)/12
    for force,moment,expected in (([2,0,0],[0,0,0],2/area),([0,0,0],[0,0,2],height/iz),
                                 ([0,0,0],[-2,0,0],np.sqrt(3)/((width-t)*(height-t)*t))):
        assert w.stresses(link,force,moment)["peak_von_mises_pa"]==pytest.approx(expected)


def test_offset_rotation_and_invalid_identity():
    tool=np.eye(4)
    tool[:3,:3]=[[0,-1,0],[1,0,0],[0,0,1]]
    tool[0,3]=2
    pose=SimpleNamespace(tool=tool,link_transforms={"forearm":np.eye(4)})
    force,moment=w.root_wrench(pose,"tool",[1,0,0],[0,1,0],[0,0,1])
    np.testing.assert_array_equal(force,[0,1,0])
    np.testing.assert_array_equal(moment,[-2,0,2])
    with pytest.raises(ValueError): w.root_wrench(pose,"base",[1,0,0],[0]*3,[0]*3)
    with pytest.raises(ValueError): w.verify_design(w.origin.prior.arms()[0],"other")


def test_zero_controls():
    data=w.study()
    assert len(data["cases"])==4
    for c in data["cases"]:
        assert all(s["zero_control"]["peak_von_mises_pa"]==0 for s in c["samples"])
