import trimesh

from scripts.compare_app_winding import compare as winding
from scripts.compare_web_adaptive_pin_pair import compare, shift_second
from scripts.prepare_complex_workcell_motion import build


def test_shift_changes_bounded_pair_exposure():
    src, _ = build()
    same = compare(src)
    shifted = compare(shift_second(src, -.02))
    assert same["delta_exposure_s"] == [0., 0.]
    assert shifted["delta_exposure_s"][0] > 0


def test_closed_inverted_box_rejected():
    mesh = trimesh.creation.box(extents=[.04, .06, .08])
    assert winding(mesh.export(file_type="glb"))["status"] == "positive_consistent"
    mesh.invert()
    assert winding(mesh.export(file_type="glb"))["status"] == "negative_volume"
