"""Prepare one synthetic GLB with explicit normals and a scaled parent."""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import audit_app_grating_tube as tube
from scripts import prepare_web_bushing_seat_case as seating
from scripts import screen_web_transform_hierarchy as hierarchy
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_textured_bank import accessor


def sha(data):
    return hashlib.sha256(data).hexdigest()


def vertex_normals(positions, faces):
    tri = positions[faces].astype(float)
    cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    normals = np.zeros_like(positions, dtype=float)
    for column in range(3):
        np.add.at(normals, faces[:, column], cross)
    lengths = np.linalg.norm(normals, axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths <= 1e-15):
        raise ValueError("Undefined vertex normal")
    return (normals/lengths[:, None]).astype("<f4")


def build(track):
    if track not in ("web", "app"):
        raise ValueError("Unknown track")
    source = seating.build() if track == "web" else tube.build()
    name = seating.BUSHING if track == "web" else "grating-forearm"
    doc, data = parse(source)
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == name]
    node = doc["nodes"][index]
    roots = doc["scenes"][doc["scene"]]["nodes"]
    if index not in roots or any(k in node for k in ("matrix", "rotation", "scale", "children")):
        raise ValueError("Expected a translated root leaf")
    if any(c["target"].get("node") == index for clip in doc.get("animations", []) for c in clip["channels"]):
        raise ValueError("Animated target")
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    primitive, = mesh["primitives"]
    if primitive.get("mode", 4) != 4 or "NORMAL" in primitive["attributes"]:
        raise ValueError("Expected triangles without authored normals")
    positions = accessor(doc, data, primitive["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
    faces = accessor(doc, data, primitive["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
    normals = vertex_normals(positions, faces)
    data += bytes(-len(data) % 4)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=normals.nbytes, target=34962))
    data += normals.tobytes()
    normal_accessor = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view, componentType=5126, type="VEC3", count=len(normals)))
    primitive["attributes"]["NORMAL"] = normal_accessor
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    center = (positions.min(axis=0).astype(float)+positions.max(axis=0).astype(float))/2
    pivot = center+np.asarray(node.get("translation", [0., 0., 0.]))
    node.update(translation=(-hierarchy.CHILD.apply(center)).tolist(), rotation=hierarchy.CHILD.as_quat().tolist())
    parent = len(doc["nodes"])
    doc["nodes"].append(dict(name="synthetic-scaled-fixture", translation=pivot.tolist(),
                             rotation=hierarchy.PARENT.as_quat().tolist(),
                             scale=hierarchy.SCALE.tolist(), children=[index]))
    roots[roots.index(index)] = parent
    doc["buffers"][0]["byteLength"] = len(data)
    result = encode(doc, data)
    # Independently import the scene and check the composed world transform.
    imported = trimesh.load_scene(io.BytesIO(result), file_type="glb", process=False)
    transform, _ = imported.graph[name]
    linear = hierarchy.PARENT.as_matrix() @ np.diag(hierarchy.SCALE) @ hierarchy.CHILD.as_matrix()
    expected = (positions.astype(float)-center)@linear.T+pivot
    actual = trimesh.transform_points(positions, transform)
    error = float(np.linalg.norm(actual-expected, axis=1).max())
    if error > 1e-9 or np.max(np.abs(np.linalg.norm(normals, axis=1)-1)) > 1e-6:
        raise ValueError("Composed transform or normal validation failed")
    return result, dict(track=track, source_sha256=sha(source), glb_sha256=sha(result), bytes=len(result),
                        target=name, vertices=len(positions), triangles=len(faces),
                        normal_sha256=sha(normals.tobytes()), max_world_transform_error_m=error,
                        submission_authorized=False, service_result_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", choices=("web", "app"), required=True)
    parser.add_argument("--output", type=Path, help="Write a new GLB; never overwrite")
    args = parser.parse_args()
    blob, manifest = build(args.track)
    if args.output:
        with args.output.open("xb") as f:
            f.write(blob)
        if sha(args.output.read_bytes()) != manifest["glb_sha256"]:
            raise ValueError("Written GLB digest mismatch")
    print(json.dumps(manifest, indent=2, allow_nan=False))
