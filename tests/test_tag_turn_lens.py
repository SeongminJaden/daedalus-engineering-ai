import numpy as np

from scripts import tag_turn_lens as study


def test_all_cells_visible_and_correct_with_one_camera():
    result = study.report()
    assert result["selected_vfov_deg"] == 60
    assert result["visible"] == [100]*9
    for key,n in (("payload",36),("border",28),("margin",36)):
        assert result["matched"][key] == [n]*9


def test_rotating_extreme_rays_clear_guard_and_sensor():
    _, base, _ = study.view.payload.inputs()
    radius = np.hypot(.045,.045)
    assert study.bounds(base,radius) is None
    camera = dict(base,vfov_deg=60)
    lo,hi = study.bounds(camera,radius)
    dx = (lo+hi)/2
    pitch = 1.2*np.tan(np.pi/6)/720
    x = radius*np.cos(np.linspace(0,2*np.pi,721))
    for error in (-pitch/2,pitch/2):
        ray = x+error
        assert np.all(dx/6+5*ray/6 > .035)
        assert np.all(np.abs(ray-dx)<640*pitch)
