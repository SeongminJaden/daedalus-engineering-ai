"""Replay the registered static WEB USDZ with identity transforms in metres."""
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.audit_web_thread_motion import motion_gaps
from scripts.check_web_threaded_obj import corner_error, gaps
from scripts.check_workcell_usdz_pin import geometry
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.prepare_web_threaded_fixture import digest

SOURCE = '67ab9c59b432c1365fbc2ed7e5ac5c4ab772fffe3fff0a92603e2e60988051fa'
DELIVERY = '2a39fdbe3b0969381ce3be7b048feaa0226888dec5e59dfb6c6670290d3f7838'


def motion(parts):
    samples = motion_gaps(parts["thread-screw-0"], parts["thread-nut-0"])
    return np.stack([row[-1] for row in samples]).reshape(5, 2, 3, 64)


def check(source, delivery):
    raw = source.read_bytes()
    if digest(raw) != SOURCE or digest(delivery.read_bytes()) != DELIVERY:
        raise ValueError('Expected nominal threaded workcell GLB and archived USDZ')
    scene = load(raw)
    original = {name: mesh_at(scene, name) for name in scene.graph.nodes_geometry}
    parts = {}
    with ZipFile(delivery) as archive:
        model = archive.read('model.usda').decode()
        for name in original:
            vertices, faces = geometry(archive, model, name)
            parts[name] = trimesh.Trimesh(vertices, faces, process=False)
    error = max(corner_error(mesh.triangles, parts[name].triangles)
                for name, mesh in original.items())
    before, after = gaps(original), gaps(parts)
    ref, out = motion(original), motion(parts)
    for index, mode in enumerate(("coupled", "rotation_only")):
        a, b = ref[:, index], out[:, index]
        print(mode, "source/delivery minima mm", a.min(), b.min(),
              "max delta um", abs(a-b).max()*1000,
              "negative per pose", (b < 0).sum(axis=(1, 2)),
              "sign changes", np.count_nonzero(np.sign(a) != np.sign(b)))
    return dict(parts=len(parts), triangles=sum(len(m.faces) for m in parts.values()),
                max_corner_um=error*1e6, samples=after.size,
                source_min_mm=float(before.min()), delivery_min_mm=float(after.min()),
                max_gap_change_um=float(abs(after-before).max()*1000),
                sign_changes=np.count_nonzero(np.sign(before) != np.sign(after)))


if __name__ == '__main__':
    print(check(*map(Path, sys.argv[1:])))
