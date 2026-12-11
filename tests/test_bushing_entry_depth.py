import numpy as np

from scripts.measure_bushing_entry_depth import entry_bracket


def test_sloped_face_reaches_disk_at_highest_tangent_point():
    # y = .780 + x, over a triangle covering the 9.8 mm radius disk.
    tri = np.array([[[-.030, .750, -.030], [.030, .810, -.030], [0., .780, .060]]])
    lo, hi = entry_bracket(tri, np.zeros(2), top=.820)
    assert lo < 30.2 <= hi
    assert hi - lo <= .001
    assert entry_bracket(tri, np.array([.10, 0.]), top=.820) is None
