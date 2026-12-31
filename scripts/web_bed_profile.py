"""Matched machining bed height maps with sparse and dense GLB positions."""
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    y, x = np.mgrid[-96:97, -128:129]
    z = np.maximum(0, 1 - ((x-37)**2 + (y+21)**2) / 64) * .12
    grid = np.arange(x.size).reshape(x.shape)
    a, b = grid[:-1, :-1].ravel(), grid[:-1, 1:].ravel()
    c, d = grid[1:, :-1].ravel(), grid[1:, 1:].ravel()
    faces = np.vstack([np.column_stack([a, b, d]), np.column_stack([a, d, c])])
    scene = trimesh.Scene()
    for name, dx in [("sparse", -140), ("dense", 140)]:
        points = np.column_stack([(x+dx).ravel(), y.ravel(), z.ravel()])/1000
        mesh = trimesh.Trimesh(points, faces, process=False)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, binary = parse(scene.export(file_type="glb"))
    data = bytearray(binary)
    mesh, = [m for m in doc["meshes"] if m["name"] == "sparse"]
    pos = doc["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    start = doc["bufferViews"][pos["bufferView"]]["byteOffset"]
    xyz = np.frombuffer(data, "<f4", 3*x.size, start).reshape(-1, 3)
    ids = np.flatnonzero(xyz[:, 2]).astype("<u2")
    raised = xyz[ids].copy()
    xyz[ids, 2] = 0
    del xyz

    def append(array):
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes))
        data.extend(array.tobytes())
        data.extend(bytes(-len(data) % 4))
        return len(doc["bufferViews"])-1

    pos["sparse"] = dict(count=len(ids), indices=dict(bufferView=append(ids), componentType=5123),
                         values=dict(bufferView=append(raised)))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, bytes(data))


def check(points):
    for dx in (-140, 140):
        lane = points[np.abs(points[:, 0]-dx)<130]
        peak = lane[lane[:, 2].argmax()]
        print(dx, len(lane), np.count_nonzero(lane[:, 2]), peak)
        np.testing.assert_allclose(peak, [dx+37, -21, .12], atol=.0001)
        assert len(lane) == 49601 and np.count_nonzero(lane[:, 2]) == 193
        grid = np.rint(lane[:, :2])
        np.testing.assert_allclose(lane[:, :2], grid, atol=.0001, rtol=0)
        assert len(np.unique(grid, axis=0)) == len(grid)
        r2 = (grid[:, 0]-dx-37)**2 + (grid[:, 1]+21)**2
        np.testing.assert_allclose(lane[:, 2], .12*np.maximum(0, 1-r2/64), atol=.00001)
        assert np.count_nonzero(lane[:, 2] > .1) == 37


if __name__ == "__main__":
    path = Path("artifacts/beta/bed-profile-001/bed-profile-001.glb")
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    if len(sys.argv) == 2:
        with ZipFile(sys.argv[1]) as archive:
            obj, = [n for n in archive.namelist() if n.endswith(".obj")]
            check(np.array([s.split()[1:4] for s in archive.read(obj).splitlines()
                            if s.startswith(b"v ")], float)*1000)
