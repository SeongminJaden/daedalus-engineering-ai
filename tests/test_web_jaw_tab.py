import io

import numpy as np
import trimesh

from scripts.web_jaw_tab import build, parse


def test_reflected_tab_matches_baked_control():
    raw = build()
    doc, _ = parse(raw)
    assert doc['materials'][0]['doubleSided'] is False
    scene = trimesh.load_scene(io.BytesIO(raw), file_type='glb', process=False)
    local = []
    for name, sign in [('inherited', -1), ('baked', 1)]:
        transform, key = scene.graph[name]
        assert np.linalg.det(transform[:3, :3]) == sign
        mesh = scene.geometry[key]
        xyz = trimesh.transform_points(mesh.vertices, transform)
        local.append(xyz - [sign * .03, 0, 0])
        a, b, c = xyz[mesh.faces].transpose(1, 0, 2)
        signed = np.cross(b-a, c-a)[:, 2]
        assert np.all(sign * signed > 0)
        assert np.isclose(sign * signed.sum() * 5e5, 928)
        np.testing.assert_allclose(mesh.vertex_normals[:, 2], 1)
    np.testing.assert_allclose(*local, atol=1e-8)
