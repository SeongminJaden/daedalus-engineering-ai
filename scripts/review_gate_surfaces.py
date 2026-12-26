"""Compare sampled local station surfaces independently of bounds and topology."""
import io
import json

import numpy as np
import trimesh

from scripts import review_workcell_gate_return as gate
from scripts.review_gate_connectivity import NODES
from scripts.prepare_animated_slide import parse, encode

TOLERANCE_MM = .1
MAX_FACES = 512
MAX_VERTICES = 1024


def meshes(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, _ = parse(blob)
    if (doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1
            or any("uri" in x for x in doc["buffers"] + doc.get("images", []))):
        raise ValueError("External resources or required extensions are unsupported")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    result = {}
    for name in NODES:
        if name not in scene.graph.nodes_geometry:
            raise ValueError("Missing station mesh")
        _, geom = scene.graph[name]
        mesh = scene.geometry[geom]
        if (not 0 < len(mesh.faces) <= MAX_FACES or len(mesh.vertices) > MAX_VERTICES
                or not np.isfinite(mesh.vertices).all()):
            raise ValueError("Unsupported station mesh size or vertices")
        result[name] = mesh
    return result


def probes(mesh):
    triangles = np.asarray(mesh.triangles)
    edges = np.concatenate(((triangles[:,0]+triangles[:,1])/2,
                            (triangles[:,1]+triangles[:,2])/2,
                            (triangles[:,2]+triangles[:,0])/2))
    return np.unique(np.concatenate((np.asarray(mesh.vertices), triangles.mean(axis=1), edges)), axis=0)


def distance(a, b):
    points = probes(a)
    _, distances, _ = trimesh.proximity.closest_point_naive(b, points)
    if not np.isfinite(distances).all():
        raise ValueError("Nonfinite surface distance")
    return float(distances.max() * 1000), len(points)


def measure(candidate):
    source = gate.source_blob()
    a, b = meshes(source), meshes(candidate)
    rows = {}
    for name in NODES:
        forward, n = distance(a[name], b[name])
        reverse, m = distance(b[name], a[name])
        worst = max(forward, reverse)
        rows[name] = dict(source_to_output_mm=forward, output_to_source_mm=reverse,
                          source_probes=n, output_probes=m, passes=worst <= TOLERANCE_MM)
    return dict(schema="daedalus.gate_surfaces.v1", source_sha256=gate.sha(source),
                output_sha256=gate.sha(candidate), tolerance_mm=TOLERANCE_MM, nodes=rows,
                changed_nodes=[n for n in NODES if not rows[n]["passes"]],
                scope="Local sampled point-to-triangle distances, not continuous Hausdorff distance. "
                      "No pose, material or physical contact is verified.")


def dented_control():
    blob = gate.source_blob()
    doc, binary = parse(blob)
    mesh, = [m for m in doc["meshes"] if m.get("name") == "transfer-gate"]
    accessor = doc["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if accessor["componentType"] != 5126 or accessor["type"] != "VEC3" or "byteStride" in view:
        raise ValueError("Unexpected gate position accessor")
    data = bytearray(binary)
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    v = np.frombuffer(data, dtype="<f4", count=accessor["count"]*3, offset=offset).reshape(-1,3)
    v[0, 0] += .004 if v[0, 0] < 0 else -.004
    # Recompute accessor bounds for a valid glTF control.
    accessor["min"], accessor["max"] = v.min(axis=0).tolist(), v.max(axis=0).tolist()
    return encode(doc, bytes(data))


if __name__ == "__main__":
    print(json.dumps(dict(synthetic=True, identity=measure(gate.source_blob()),
                          dented=measure(dented_control())), indent=2, allow_nan=False))
