import io
import math

import numpy as np
from PIL import Image

from scripts.prepare_web_textured_bank import accessor
from scripts.web_dial import EXT, build, parse


def test_dial_rotation_and_needle():
    doc, data = parse(build())
    assert EXT in doc['extensionsRequired']
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        uv = accessor(doc, data, prim['attributes']['TEXCOORD_0'], 5126, 'VEC2', 2, '<f4')
        info = doc['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']
        assert info['index'] == 0
        if mesh['name'] == 'rotated':
            transform = info['extensions'][EXT]
            a = transform['rotation']
            c, s = math.cos(a), math.sin(a)
            uv = uv @ [[c, s], [-s, c]] + transform['offset']
        np.testing.assert_allclose(uv, [[0, 0], [0, 1], [1, 1], [1, 0]], atol=1e-7)
    view = doc['bufferViews'][doc['images'][doc['textures'][0]['source']]['bufferView']]
    start = view.get('byteOffset', 0)
    with Image.open(io.BytesIO(data[start:start+view['byteLength']])) as image:
        assert image.getpixel((166, 51)) == (207, 54, 27)
        assert image.getpixel((51, 89)) == (228, 230, 219)


def test_baked_texture_with_compensating_uvs():
    from scripts.check_web_dial import sample

    # A non-square image also checks that sampling follows the returned dimensions.
    pixels = np.arange(18).reshape(2, 3, 3)
    y, x = np.indices((2, 3))
    u, v = (x + .5) / 3, 1 - (y + .5) / 2
    baked = np.rot90(pixels)
    np.testing.assert_array_equal(sample(baked, 1-v, u), pixels)
    assert not np.array_equal(sample(baked, u, v), pixels)
