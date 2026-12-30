import numpy as np

from scripts.web_guard_rack import EXT, accessor, build, parse, source_centers


def test_bar_spacing_and_nominal_passage():
    raw = build()
    doc, data = parse(raw)
    assert EXT in doc['extensionsRequired']
    assert all(n['mesh'] == 0 for n in doc['nodes'])
    index = doc['meshes'][0]['primitives'][0]['attributes']['POSITION']
    points = accessor(doc, data, index, 5126, 'VEC3', 3, '<f4')
    np.testing.assert_allclose(np.ptp(points, axis=0)*1000, [10, 250, 12])
    rows = source_centers(raw).reshape(2, 9, 3)
    np.testing.assert_allclose(rows[:, 0, 2], [-150, 150])
    for row in rows:
        np.testing.assert_allclose(row[:, 0], np.arange(-200, 201, 50), atol=1e-5)
        np.testing.assert_allclose(np.diff(row[:, 0])-10, 40, atol=1e-5)
