import io

import numpy as np
from PIL import Image

from scripts.prepare_animated_slide import parse
from scripts.web_dock_marker import build


def test_dock_marker():
    raw = build()
    assert raw == build()
    doc, data = parse(raw)

    def payload(item):
        view = doc["bufferViews"][item["bufferView"]]
        start = view.get("byteOffset", 0)
        return data[start:start + view["byteLength"]]

    images = {}
    for mesh in doc["meshes"]:
        prim, = mesh["primitives"]
        mat = doc["materials"][prim["material"]]
        name = mat["name"]
        tex = doc["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
        sampler = doc["samplers"][tex["sampler"]]
        assert sampler["wrapS"] == (33648 if name == "mirror" else 33071)
        uv = doc["accessors"][prim["attributes"]["TEXCOORD_0"]]
        span = 2 if name == "mirror" else 1
        np.testing.assert_array_equal(np.frombuffer(payload(uv), "<f4"),
                                      [0, 1, span, 1, span, 0, 0, 0])
        images[name] = np.array(Image.open(io.BytesIO(payload(doc["images"][tex["source"]]))))
    tile = images["mirror"]
    target = images["reference"]
    np.testing.assert_array_equal(np.concatenate((tile, tile[:, ::-1]), axis=1), target)
    repeated = np.tile(tile, (1, 2, 1))
    assert target[40, [96, 160, 351, 415], 0].tolist() == [25, 245, 245, 25]
    assert repeated[40, [96, 160, 351, 415], 0].tolist() == [25, 245, 25, 245]
