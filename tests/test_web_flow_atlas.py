import io

import numpy as np
from PIL import Image

from scripts.prepare_web_textured_bank import accessor
from scripts.web_flow_atlas import EXT, build, parse


def test_matching_atlas_and_baked_tile():
    doc, data = parse(build())
    assert EXT in doc['extensionsRequired']
    uv = {}
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        coord = accessor(doc, data, prim['attributes']['TEXCOORD_0'], 5126, 'VEC2', 2, '<f4')
        info = doc['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']
        assert info['index'] == 0
        transform = info.get('extensions', {}).get(EXT, {})
        uv[mesh['name']] = coord * transform.get('scale', [1, 1]) + transform.get('offset', [0, 0])
    np.testing.assert_array_equal(uv['atlas'], uv['baked'])
    np.testing.assert_array_equal(uv['atlas'], [[.5, 1], [1, 1], [1, 0], [.5, 0]])
    image = doc['images'][doc['textures'][0]['source']]
    view = doc['bufferViews'][image['bufferView']]
    start = view.get('byteOffset', 0)
    with Image.open(io.BytesIO(data[start:start+view['byteLength']])) as img:
        pixels = np.asarray(img)
    np.testing.assert_array_equal(pixels[:, :128], pixels[:, 128:][:, ::-1])
    assert pixels[16, 128+88, 0] == 246 and pixels[16, 128+39, 0] == 25
