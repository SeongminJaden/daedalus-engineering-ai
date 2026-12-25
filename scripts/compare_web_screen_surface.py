"""Compare a returned inspection screen against the synthetic workcell source."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_topology import topology
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_occlusion_workcell import SCREEN, prepare


def screen_mesh(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    if SCREEN not in scene.graph.nodes_geometry:
        raise ValueError("Named inspection screen missing")
    transform, name = scene.graph[SCREEN]
    mesh = scene.geometry[name].copy()
    mesh.apply_transform(transform)
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("Empty or nonfinite screen")
    return mesh


def sampled_distance(source, target):
    points = np.concatenate((source.vertices, source.triangles_center))
    if len(points) > 4096 or len(target.faces) > 8192 or len(points)*len(target.faces) > 1_000_000:
        raise ValueError("Screen distance budget exceeded")
    maximum = 0.
    for start in range(0, len(points), 32):
        _, distances, _ = trimesh.proximity.closest_point_naive(target, points[start:start+32])
        maximum = max(maximum, float(distances.max()))
    return maximum * 1000


def compare(candidate, tolerance_mm=.1, source=None):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    if source is None:
        source, _ = prepare()
    digest = lambda b: hashlib.sha256(b).hexdigest()
    result = dict(schema="daedalus.web_screen_surface.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), tolerance_mm=tolerance_mm,
                  scope="Static world-frame screen only. Vertex and face-centroid distances "
                        "are sampled, not a continuous surface bound or camera visibility result.")
    try:
        a, b = screen_mesh(source), screen_mesh(candidate)
        forward, reverse = sampled_distance(a, b), sampled_distance(b, a)
        ta, tb = topology(a), topology(b)
        fields = ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles")
        changed = [k for k in fields if ta[k] != tb[k]]
        result.update(source_topology=ta, supplied_topology=tb, changed_topology=changed,
                      source_to_supplied_mm=forward, supplied_to_source_mm=reverse,
                      status="review" if changed or max(forward, reverse) > tolerance_mm else "within_screen")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def missing_face_control(blob):
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == SCREEN]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    accessor = dict(doc["accessors"][primitive["indices"]])
    view = doc["bufferViews"][accessor["bufferView"]]
    if (accessor["componentType"] != 5123 or accessor["type"] != "SCALAR"
            or accessor["count"] < 6 or accessor["count"] % 3 or view["buffer"] != 0
            or "byteStride" in view or "sparse" in accessor or len(data) % 4):
        raise ValueError("Unsupported screen index layout")
    indices = np.frombuffer(data, dtype="<u2", count=accessor["count"],
                            offset=view.get("byteOffset", 0)+accessor.get("byteOffset", 0))[3:].copy()
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=indices.nbytes, target=34963))
    accessor.update(bufferView=len(doc["bufferViews"])-1, count=len(indices))
    accessor.pop("byteOffset", None)
    accessor.pop("min", None)
    accessor.pop("max", None)
    doc["accessors"].append(accessor)
    primitive["indices"] = len(doc["accessors"])-1
    data += indices.tobytes()
    data += bytes(-len(data) % 4)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = prepare()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identity=compare(source), missing_face=compare(missing_face_control(source)))
    print(json.dumps(result, indent=2, allow_nan=False))
