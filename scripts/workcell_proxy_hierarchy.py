"""Check whether an origin node protects local collision placement after GLB reload."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
import trimesh

from scripts.workcell_proxy_precision import load, replay

FLAT = "f6bd5b1565c900f6120ead86b043ecfa092a9aedeb7d9645b0ca4a8cb982f95d"
ROOT_NODE = "cell-origin"
ORIGIN = np.array([4096., 0., 4096.])


def hierarchy(scene):
    out = trimesh.Scene()
    out.geometry.update(scene.geometry)
    out.graph.update(frame_to=ROOT_NODE, matrix=trimesh.transformations.translation_matrix(ORIGIN))
    for name in sorted(scene.graph.nodes_geometry):
        matrix, key = scene.graph[name]
        out.graph.update(frame_to=name, frame_from=ROOT_NODE, matrix=matrix.astype(np.float32), geometry=key)
    return out.export(file_type="glb", include_normals=False)


def placements(scene, blob):
    length, kind = struct.unpack_from("<I4s", blob, 12)
    if kind != b"JSON":
        raise ValueError("Missing GLB manifest")
    doc = json.loads(blob[20:20+length])
    nodes = doc["nodes"]
    root, = doc["scenes"][doc.get("scene", 0)]["nodes"]
    parent = nodes[root]
    children = [nodes[i] for i in parent.get("children", [])]
    if (parent["name"] != ROOT_NODE or len(children) != len(scene.graph.nodes_geometry)
            or {c["name"] for c in children} != set(scene.graph.nodes_geometry)
            or len(doc["meshes"]) != 1 or any(c.get("mesh") != 0 for c in children)):
        raise ValueError("Unexpected collision hierarchy")
    saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    if not np.array_equal(saved.graph[ROOT_NODE][0], trimesh.transformations.translation_matrix(ORIGIN)):
        raise ValueError("Unexpected parent transform")
    local, world = {}, {}
    for name in sorted(scene.graph.nodes_geometry):
        before, a = scene.graph[name]
        after, b = saved.graph.get(frame_to=name, frame_from=ROOT_NODE)
        if not (np.array_equal(before.astype(np.float32), after)
                and np.array_equal(scene.geometry[a].vertices, saved.geometry[b].vertices)
                and np.array_equal(scene.geometry[a].faces, saved.geometry[b].faces)):
            raise ValueError("Changed child transform or mesh")
        t = after[:3, 3]
        local[name] = t-before[:3, 3]
        world[name] = (ORIGIN.astype(np.float32)+t.astype(np.float32)).astype(float)-ORIGIN-before[:3, 3]
    return [(4096, local), (4096, world)]


def study(path):
    flat = load("workcell-proxy-precision-v1.json", FLAT)
    record = {}
    def variants(scene):
        blob = hierarchy(scene)
        record.update(glb_sha256=sha256(blob).hexdigest(), glb_bytes=len(blob), children=len(scene.graph.nodes_geometry))
        return placements(scene, blob)
    (local, world), reserve = replay(path, variants)
    if reserve != flat["reserve_um"]:
        raise ValueError("Reserve changed")
    return dict(schema="daedalus.proxy_hierarchy.v1", flat_sha256=FLAT, hierarchy=record,
                flat_world=flat["cases"][-1], local_children=local, composed_world_float32=world)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
