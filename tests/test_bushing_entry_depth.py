import numpy as np

from scripts.measure_bushing_entry_depth import entry_bracket


def test_sloped_face_reaches_disk_at_highest_tangent_point():
    # y = .780 + x, over a triangle covering the 9.8 mm radius disk.
    tri = np.array([[[-.030, .750, -.030], [.030, .810, -.030], [0., .780, .060]]])
    lo, hi = entry_bracket(tri, np.zeros(2), top=.820)
    assert lo < 30.2 <= hi
    assert hi - lo <= .001
    assert entry_bracket(tri, np.array([.10, 0.]), top=.820) is None


def test_registration_contact_replays_with_an_admissible_axis():
    from scripts.compare_bushing_profile_clearance import registration_entry

    # y = 0.770 + 0.2x. The highest point in the inflated disk is at its +X edge.
    tri = np.array([[[-.03, .764, -.03], [.03, .776, -.03], [0., .770, .06]]])
    result = registration_entry(tri, np.zeros(2), 9.98, .1)
    lo, hi = result["earliest_contact_travel_mm"]
    expected = 1000 * (.790 - (.770 + .2 * .01008))
    assert lo < expected <= hi
    assert np.linalg.norm(result["witness_axis_offset_xz_mm"]) <= .100000001
    assert result["witness_radial_margin_um"] <= 0
    assert registration_entry(tri, np.array([.1, 0.]), 9.98, .1)["earliest_contact_travel_mm"] is None
