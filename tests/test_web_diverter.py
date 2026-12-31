import numpy as np

from scripts.prepare_web_textured_bank import accessor
from scripts.web_diverter import build, parse


def test_static_joint_aperture():
    doc, data = parse(build())
    nodes = {node['name']: node for node in doc['nodes']}
    attrs = {n: doc['meshes'][v['mesh']]['primitives'][0]['attributes']
             for n, v in nodes.items() if 'mesh' in v}
    x = {n: accessor(doc, data, a['POSITION'], 5126, 'VEC3', 3, '<f4')[:, 0] * 1000
         for n, a in attrs.items()}
    skin = doc['skins'][nodes['gate']['skin']]
    joint, = skin['joints']
    inverse = accessor(doc, data, skin['inverseBindMatrices'], 5126, 'MAT4', 16, '<f4')
    offset = 1000 * (doc['nodes'][joint]['translation'][0] + float(inverse[0, 12]))
    assert not accessor(doc, data, attrs['gate']['JOINTS_0'], 5121, 'VEC4', 4, 'u1').any()
    weights = accessor(doc, data, attrs['gate']['WEIGHTS_0'], 5126, 'VEC4', 4, '<f4')
    assert np.all(weights[:, 0] == 1) and not weights[:, 1:].any()
    raw = x['rail'].min() - x['gate'].max()
    baked = x['fixed'].min() - x['reference'].max()
    np.testing.assert_allclose([raw, raw-offset, baked], [30, 18, 18], atol=1e-5)

    # A common pivot cancels when comparing the two lanes. Leaving the
    # joint offset unscaled is a sensitivity control for the editor preview.
    for scale in (1., 1.5, 2.):
        correct = scale * (raw - offset)
        stalled = scale * raw - offset
        np.testing.assert_allclose([correct, stalled - correct],
                                   [scale * baked, (scale - 1) * 12], atol=1e-5)
        if scale == 2:
            assert correct < 42 < stalled
