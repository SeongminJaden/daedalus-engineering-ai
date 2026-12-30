import numpy as np
import pytest

from scripts.web_jaw_pose import apertures, build, parse


def test_static_jaw_pose():
    doc, data = parse(build())
    assert 'animations' not in doc
    assert all('weights' not in n and 'matrix' not in n for n in doc['nodes'])

    def positions(index):
        acc = doc['accessors'][index]
        view = doc['bufferViews'][acc['bufferView']]
        return np.frombuffer(data, '<f4', count=3*acc['count'],
                             offset=view['byteOffset']).reshape(-1, 3)

    base, posed = [], []
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        xyz = positions(prim['attributes']['POSITION'])
        base.append(xyz)
        if mesh['name'] == 'weighted':
            target, = prim['targets']
            weight, = mesh['weights']
            xyz = xyz + weight*positions(target['POSITION'])
        posed.append(xyz)
    np.testing.assert_allclose(apertures(np.vstack(base)*1000), [20, 12], atol=1e-5)
    np.testing.assert_allclose(apertures(np.vstack(posed)*1000), [12, 12], atol=1e-5)
    with pytest.raises(ValueError, match='Missing jaw'):
        apertures(posed[0]*1000)
