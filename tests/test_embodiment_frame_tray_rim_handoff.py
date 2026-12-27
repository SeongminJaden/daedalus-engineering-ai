import pytest
from projects.manipulator import embodiment_frame_tray_rim_handoff as s


def test_fixed_geometry_and_rejected_predecessor():
    assert s.geometry()["goal_m"]==[.435,.110,.165]
    assert s.terminal({"status":"failed"},None) is None
    prefix,label=map(s.io.pinned,(s.SOURCE,s.previous.drain.RELEASE))
    assert s.terminal(prefix,label)==prefix["qualified_end"]
    prefix["qualified_end"]["qd_rad_s"][0]+=.001
    with pytest.raises(ValueError):
        s.terminal(prefix,label)
