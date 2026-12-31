"""Two optical fork stations with matched indexed and expanded receivers."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode


def build():
    views, accessors, meshes = [], [], []
    data = bytearray()

    def store(a, vector):
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes,
                          target=34962 if vector else 34963))
        data.extend(a.tobytes())
        accessors.append(dict(bufferView=len(views)-1, count=len(a),
                              componentType=5126 if vector else 5125,
                              type='VEC3' if vector else 'SCALAR',
                              min=a.min(axis=0, keepdims=not vector).tolist(),
                              max=a.max(axis=0, keepdims=not vector).tolist()))
        return len(accessors)-1

    box = trimesh.creation.box(extents=[.006, .018, .032])
    indices = store(box.faces.astype('<u4').ravel(), False)
    for row in range(2):
        parts = []
        for side, x in enumerate((-.008, .008)):
            points = box.vertices + [x, row * .04, 0]
            expanded = row == 0 and side == 1
            if expanded:
                points = points[box.faces.ravel()]
            part = dict(attributes=dict(POSITION=store(points.astype('<f4'), True)), material=side)
            if not expanded:
                part['indices'] = indices
            parts.append(part)
        meshes.append(dict(primitives=parts))
    colors = [[1, 0, 0, 1], [0, 0, 1, 1]]
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0, 1])],
               nodes=[dict(mesh=0, name='mixed'), dict(mesh=1, name='control')],
               meshes=meshes, buffers=[dict(byteLength=len(data))], bufferViews=views,
               accessors=accessors, materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=c))
                                               for c in colors])
    return encode(doc, bytes(data))


if __name__ == '__main__':
    path = Path('artifacts/beta/fork-sensor-001/fork-sensor-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    source = trimesh.load_scene(path)
    expected = {}
    for mesh in source.dump():
        key = tuple(np.rint(mesh.centroid * 1000).astype(int))
        expected[key] = mesh
    assert len(expected) == 4
    if path.with_suffix('.zip').exists():
        with ZipFile(path.with_suffix('.zip')) as archive:
            obj = archive.read(path.stem + '.obj')
            mtl = archive.read(path.stem + '.mtl')
        result = trimesh.load_scene(BytesIO(obj), file_type='obj', group_material=False,
                                    split_objects=True, resolver={path.stem + '.mtl': mtl})
        for part in result.dump():
            key = tuple(np.rint(part.centroid * 1000).astype(int))
            original = expected.pop(key)
            np.testing.assert_allclose(part.triangles, original.triangles, atol=1e-8)
            np.testing.assert_array_equal(part.visual.material.diffuse[:3],
                                          original.visual.material.baseColorFactor[:3])
            part.merge_vertices()
            assert part.is_volume
            print(key, len(part.faces), round(part.volume * 1e9, 3))
        assert not expected
