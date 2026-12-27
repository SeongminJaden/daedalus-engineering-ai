"""Exercise surface review on a single retessellated synthetic workcell bushing."""
import json

import numpy as np

from scripts import review_workcell_material_surface as surface
from scripts import study_workcell_packed_material as material
from scripts import preflight_app_input_limits as app_limits


def subdivide(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    ab, bc, ca = (a+b)/2, (b+c)/2, (c+a)/2
    return np.stack((np.stack((a, ab, ca), axis=1),
                     np.stack((ab, b, bc), axis=1),
                     np.stack((ca, bc, c), axis=1),
                     np.stack((ab, bc, ca), axis=1)), axis=1).reshape(-1, 3, triangles.shape[-1])


def retessellate(source, name):
    doc, binary = material.parse(source)
    positions, uv, *_ = material.binding(doc, binary, name)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    if set(prim["attributes"]) != {"POSITION", "TEXCOORD_0"}:
        raise ValueError("Expected position and UV only")
    raw = bytearray(binary)

    def append(values, component, kind, dtype):
        values = np.asarray(values, dtype=dtype)
        raw.extend(bytes(-len(raw) % 4))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=values.nbytes))
        raw.extend(values.tobytes())
        index = len(doc["accessors"])
        matrix = values.reshape(len(values), -1)
        doc["accessors"].append(dict(bufferView=view, componentType=component, type=kind,
                                     count=len(values), min=matrix.min(axis=0).tolist(),
                                     max=matrix.max(axis=0).tolist()))
        return index

    p, t = subdivide(positions).reshape(-1, 3), subdivide(uv).reshape(-1, 2)
    prim["attributes"] = dict(POSITION=append(p, 5126, "VEC3", "<f4"),
                              TEXCOORD_0=append(t, 5126, "VEC2", "<f4"))
    prim["indices"] = append(np.arange(len(p)), 5125, "SCALAR", "<u4")
    doc["buffers"][0]["byteLength"] = len(raw)
    return material.encode(doc, bytes(raw))


def audit():
    source, _ = material.build()
    name = material.texture.bank.NAMES[0]
    candidate = retessellate(source, name)
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    x, y = material.binding(a, ab, name), material.binding(b, bb, name)
    try:
        material.compare(source, candidate)
    except ValueError:
        exact_status = "unresolved"
    else:
        raise AssertionError("Expected changed topology")
    limits = []
    for blob in (source, candidate):
        report = app_limits.audit(blob)
        limits.append({k: report[k] for k in ("sha256", "triangle_instances", "conservative_pixels",
                                             "within_conservative_limits")})
    return dict(schema="daedalus.workcell_surface_retessellation.v1", node=name,
                source_sha256=material.digest(source), candidate_sha256=material.digest(candidate),
                source_triangles=len(x[0]), candidate_triangles=len(y[0]),
                source_bytes=len(source), candidate_bytes=len(candidate), exact_status=exact_status,
                app_input_limits=limits, forward=surface.direction(x, y, surface.SAMPLES, True),
                reverse=surface.direction(y, x, surface.SAMPLES, False),
                scope="One authored bushing is subdivided. Local synthetic control, no service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
