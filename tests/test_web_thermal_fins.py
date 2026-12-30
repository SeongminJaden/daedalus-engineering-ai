import numpy as np

from scripts.web_thermal_fins import build, parse


def test_fin_classes():
    doc, data = parse(build())
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        acc = doc['accessors'][prim['attributes']['COLOR_0']]
        assert acc['normalized'] and acc['componentType'] == 5121 and acc['type'] == 'VEC4'
        view = doc['bufferViews'][acc['bufferView']]
        colors = np.frombuffer(data, 'u1', count=acc['count']*4,
                               offset=view['byteOffset']).reshape(8, 8, 4)
        factor = doc['materials'][prim['material']]['pbrMetallicRoughness']['baseColorFactor']
        effective = colors * factor
        assert np.all(effective == effective[:, :1])
        assert np.all(effective[:, :, 1:] == [100, 20, 255])
        assert effective[:, 0, 0].tolist() == [32, 64, 80, 112, 120, 96, 72, 48]
        assert np.flatnonzero(effective[:, 0, 0] > 100).tolist() == [3, 4]
        if mesh['name'] == 'scaled':
            assert np.flatnonzero(colors[:, 0, 0] > 100).tolist() == [1, 2, 3, 4, 5, 6]
