import io

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse
from scripts.web_yard_flags import build


def test_matched_flags():
    raw = build()
    assert raw == build()
    doc, _ = parse(raw)
    scene = trimesh.load_scene(io.BytesIO(raw), file_type='glb', process=False)
    assert len(scene.geometry) == 4
    images = []
    for name, x, both in [('warning', -.24, True), ('control', .24, False)]:
        node, = [n for n in doc['nodes'] if n['name'] == name]
        prim, = doc['meshes'][node['mesh']]['primitives']
        assert doc['materials'][prim['material']]['doubleSided'] is both
        flag = scene.geometry[name]
        np.testing.assert_allclose(flag.bounds, [[x-.16, .92, 0], [x+.16, 1.08, 0]], atol=1e-7)
        np.testing.assert_allclose(flag.face_normals, [[0, 0, 1]]*2)
        assert scene.geometry[name+'post'].bounds[1, 0] < x-.15
        images.append(np.asarray(flag.visual.material.baseColorTexture))
    assert images[0].shape[:2] == (160, 320)
    np.testing.assert_array_equal(*images)
