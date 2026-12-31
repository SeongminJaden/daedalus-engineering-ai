import io

import numpy as np
from PIL import Image

from scripts.web_grip_finish import build, parse


def test_grip_normal_strength_matches_baked_horizontal_slopes():
    doc, data = parse(build())
    slopes = {}
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        tangent = doc['accessors'][prim['attributes']['TANGENT']]
        offset = doc['bufferViews'][tangent['bufferView']]['byteOffset']
        values = np.frombuffer(data, dtype='<f4', count=16, offset=offset)
        np.testing.assert_array_equal(values.reshape(4, 4), [[1, 0, 0, -1]] * 4)
        tex = doc['materials'][prim['material']]['normalTexture']
        img = doc['images'][doc['textures'][tex['index']]['source']]
        view = doc['bufferViews'][img['bufferView']]
        start = view.get('byteOffset', 0)
        with Image.open(io.BytesIO(data[start:start + view['byteLength']])) as image:
            raw = np.asarray(image, dtype=float) * 2 - 255
        slopes[mesh['name']] = raw[:, :, 0] * tex.get('scale', 1) / raw[:, :, 2]
    np.testing.assert_allclose(slopes['reduced'], slopes['baked'])
    np.testing.assert_allclose(slopes['full'], 3 * slopes['baked'])
    assert np.count_nonzero(np.diff(np.sign(slopes['full'][0]))) == 11
