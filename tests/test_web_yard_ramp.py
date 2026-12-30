import io

import numpy as np
from PIL import Image

from scripts.prepare_animated_slide import parse
from scripts.web_yard_ramp import build


def test_ramp_factor():
    doc, data = parse(build())

    def image(binding):
        source = doc['textures'][binding['index']]['source']
        view = doc['bufferViews'][doc['images'][source]['bufferView']]
        start = view.get('byteOffset', 0)
        return np.asarray(Image.open(io.BytesIO(data[start:start+view['byteLength']])))

    colors, raw, effective = {}, {}, {}
    for mesh in doc['meshes']:
        name = mesh['name']
        prim, = mesh['primitives']
        mat = doc['materials'][prim['material']]['pbrMetallicRoughness']
        colors[name] = image(mat['baseColorTexture'])
        raw[name] = image(mat['metallicRoughnessTexture'])[:, :, 1]
        effective[name] = raw[name] * mat['roughnessFactor']
    np.testing.assert_array_equal(colors['scaled'], colors['baked'])
    np.testing.assert_array_equal(effective['scaled'], effective['baked'])
    assert effective['scaled'][500, [160, 390]].tolist() == [24, 104]
    assert raw['scaled'][500, [160, 390]].tolist() == [48, 208]
    assert np.all(raw['scaled'] != effective['baked'])
