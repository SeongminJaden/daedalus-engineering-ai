from scripts.compare_web_screen_visibility import open_screen
from scripts.compare_web_screen_surface import screen_mesh
from scripts.prepare_web_occlusion_workcell import prepare


def test_open_screen_retains_bounds_and_removes_faces():
    source, _ = prepare()
    a, b = screen_mesh(source), screen_mesh(open_screen(source))
    assert len(a.faces) == 12 and len(b.faces) == 8
    assert abs(a.bounds-b.bounds).max() < 1e-8


def test_open_screen_changes_elevated_visibility():
    from scripts.audit_web_occlusion_return import compare
    source, _ = prepare()
    result = compare(open_screen(source), views=("elevated",))
    assert result["rows"][0]["transitions"] == {"occluded_to_visible": 25}
