import numpy as np

from scripts import tag_turn_guard as control


def test_guard_matches_ray_plane_intersection():
    blob, camera, _ = control.payload.inputs()
    center, eye = np.asarray(camera["target"]), np.asarray(camera["eye"])
    targets = control.visibility.probe_targets(blob, camera).reshape(-1, 3)
    plane = center[1]+.1
    points = eye+(targets-eye)*((plane-eye[1])/(targets[:,1]-eye[1]))[:,None]
    for width in (10, 30, 50, 70):
        mask = control.visibility.blocked(eye, targets, control.guard(center, width))
        expected = (np.abs(points[:,0]-center[0]) <= width/2000) & (np.abs(points[:,2]-center[2]) <= .06)
        np.testing.assert_array_equal(mask, expected)


def test_occluded_errors_do_not_count_as_visible_agreement():
    result = control.report()
    assert result["unmasked"][3::2] == [10]*3
    narrow, moderate, wide, full = result["rows"]
    assert moderate["mismatches"][3::2] == [6,4,7]
    assert wide["visible"][3::2] == [2]*3
    assert wide["mismatches"][3::2] == [0]*3
    assert full["mismatches"] == [None]*9
