"""Verify a local seam pair with world placement carried by a GLB node."""
from hashlib import sha256
from io import BytesIO
import json
import struct

import numpy as np
import trimesh

from scripts.check_seam_pair import compare, payload
from scripts.check_workcell_parent import manifest
from scripts.workcell_seam_precision import TARGET, fixture, merge, round_trip, variant


def place(blob, origin):
    doc = manifest(blob)
    node, = doc["nodes"]
    if set(node) != {"name", "mesh"} or not np.isfinite(origin):
        raise ValueError("Expected a single untransformed mesh and a finite origin")
    node["translation"] = [origin, 0., 0.]
    chunk = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    chunk += b" " * (-len(chunk) % 4)
    rest = blob[20 + struct.unpack_from("<I", blob, 12)[0]:]
    return struct.pack("<4sIII4s", b"glTF", 2, 20+len(chunk)+len(rest), len(chunk), b"JSON") + chunk + rest


def decode(blob, local, origin):
    doc, data = payload(blob)
    original, expected = payload(local)
    if doc["nodes"][0].pop("translation", None) != [origin, 0., 0.] or doc != original or data != expected:
        raise ValueError("Unexpected placement or changed local geometry")
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    node, = scene.graph.nodes_geometry
    matrix, key = scene.graph[node]
    if not np.array_equal(matrix, trimesh.transformations.translation_matrix([origin, 0, 0])):
        raise ValueError("Unexpected decoded transform")
    return scene.geometry[key].vertices


def study():
    base, source, _ = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    mesh = merge(scene)
    local = [round_trip(mesh, 0, gap)[0] for gap in (0, 2)]
    check = compare(*local)
    results = []
    for origin in (64, 4096):
        blobs = [place(raw, origin) for raw in local]
        a, b = [decode(blob, raw, origin) for blob, raw in zip(blobs, local)]
        expected = np.concatenate((mesh.vertices[:, 0], mesh.vertices[mesh.faces[0], 0]))
        target = expected.copy()
        target[-3:] += 2e-6
        placement_error = max(np.max(np.abs((v[:, 0] + origin) - (x + origin)))
                              for v, x in ((a, expected), (b, target)))

        def offsets(dtype):
            x, y = (np.asarray(v[-3:, 0], dtype=dtype) + dtype(origin) for v in (a, b))
            return ((y-x).astype(float)*1e6).tolist()
        results.append(dict(x_origin_m=origin, control_sha256=sha256(blobs[0]).hexdigest(),
                            shifted_sha256=sha256(blobs[1]).hexdigest(),
                            max_pair_x_error_um=float(placement_error*1e6),
                            local_offsets_um=check["x_offsets_um"], world_binary64_um=offsets(np.float64),
                            world_binary32_um=offsets(np.float32)))
    return dict(schema="daedalus.seam_translation.v1", source_sha256=base["source_sha256"], results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
