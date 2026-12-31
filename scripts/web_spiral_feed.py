"""Two helical feed tracks with identical surfaces and different primitive modes."""
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode

STEPS = 1024


def build():
    angle = np.repeat(np.linspace(0, 4*np.pi, STEPS+1), 2)
    radius = np.tile([.06, .09], STEPS+1)
    points = np.column_stack([radius*np.cos(angle), radius*np.sin(angle),
                              angle*.04/(2*np.pi)]).astype("<f4")
    i = np.arange(2*STEPS, dtype="<u2")
    faces = np.column_stack([i+i%2, i+1-i%2, i+2]).astype("<u2")
    data = points.tobytes() + faces.tobytes()
    doc = dict(
        asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0, 1])],
        nodes=[dict(mesh=0, name="strip", translation=[-.12, 0, 0]),
               dict(mesh=1, name="list", translation=[.12, 0, 0])],
        meshes=[dict(primitives=[dict(mode=5, attributes=dict(POSITION=0))]),
                dict(primitives=[dict(mode=4, attributes=dict(POSITION=0), indices=1)])],
        buffers=[dict(byteLength=len(data))],
        bufferViews=[dict(buffer=0, byteLength=points.nbytes, target=34962),
                     dict(buffer=0, byteOffset=points.nbytes, byteLength=faces.nbytes, target=34963)],
        accessors=[dict(bufferView=0, componentType=5126, type="VEC3", count=len(points),
                        min=points.min(0).tolist(), max=points.max(0).tolist()),
                   dict(bufferView=1, componentType=5123, type="SCALAR", count=faces.size)])
    return encode(doc, data), points[faces]


def projected_area(triangles):
    a, b, c = triangles.astype(float).transpose(1, 0, 2)
    return np.cross(b-a, c-a)[:, 2]/2


if __name__ == "__main__":
    raw, source = build()
    expected = STEPS * (.09**2-.06**2) * np.sin(4*np.pi/STEPS)/2
    assert (projected_area(source) > 0).all()
    np.testing.assert_allclose(projected_area(source).sum(), expected, rtol=1e-6)
    path = Path("artifacts/beta/spiral-feed-001/spiral-feed-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    if len(sys.argv) == 2:
        triangles = trimesh.load_mesh(sys.argv[1], process=False).triangles
        # This WEB STL maps metres to millimetres and (x,y,z) to (x,-z,y).
        triangles = triangles[:, :, [0, 2, 1]] * [0.001, 0.001, -0.001]
        for sign in (-1, 1):
            lane = triangles[sign*triangles[:, :, 0].mean(axis=1) > 0]
            area = projected_area(lane)
            print(sign, len(lane), area.min(), area.sum(), np.ptp(lane[:, :, 2]))
            assert len(lane) == 2*STEPS and (area > 0).all()
            np.testing.assert_allclose(area.sum(), expected, rtol=1e-6)
            from scipy.spatial import cKDTree
            local = lane - [sign*.12, 0, 0]
            _, idx = cKDTree(local.mean(axis=1)).query(source.astype(float).mean(axis=1))
            assert len(np.unique(idx)) == len(source)
            errors = [np.abs(np.roll(local[idx], shift, axis=1) - source).max(axis=(1, 2))
                      for shift in range(3)]
            error_mm = np.min(errors, axis=0).max()*1000
            print("Maximum coordinate change (mm)", error_mm)
            assert error_mm < .00002
