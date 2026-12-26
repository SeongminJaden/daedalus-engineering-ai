"""Measure the facing convention of a reflected synthetic workcell instance."""
import hashlib
import json

import numpy as np

from scripts import prepare_web_textured_bank as bank
from scripts import compact_web_animation_keys as compact
from scripts import screen_web_bushing_instances as instances
from scripts.prepare_animated_slide import encode, parse

NAME = bank.bank.NAMES[1]


def facing(positions, faces, linear):
    positions, faces, linear = map(np.asarray, (positions, faces, linear))
    if linear.shape != (3, 3) or not np.isfinite(linear).all() or abs(np.linalg.det(linear)) < 1e-12:
        raise ValueError("Expected a nonsingular finite transform")
    triangles = positions[faces]
    local = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    valid = np.linalg.norm(local, axis=1) > 1e-12
    if not valid.any():
        raise ValueError("No nondegenerate faces")
    world = triangles@linear.T
    cross = np.cross(world[:, 1]-world[:, 0], world[:, 2]-world[:, 0])[valid]
    expected = local[valid]@np.linalg.inv(linear)
    dot = np.einsum("ij,ij->i", cross, expected)
    corrected = dot*np.sign(np.linalg.det(linear))
    return dict(valid_faces=int(valid.sum()), degenerate_faces=int((~valid).sum()),
                naive_reversed=int((dot < 0).sum()), corrected_reversed=int((corrected < 0).sum()))


def audit():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    doc, data = parse(base)
    node, = [n for n in doc["nodes"] if n.get("name") == NAME]
    if any(k in node for k in ("matrix", "rotation", "scale", "children")):
        raise ValueError("Expected translated leaf")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    p = bank.accessor(doc, data, primitive["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
    f = bank.accessor(doc, data, primitive["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
    node["scale"] = [-1., 1., 1.]
    reflected = encode(doc, data)
    return dict(schema="daedalus.web_reflected_winding.v1", node=NAME,
                base_sha256=hashlib.sha256(base).hexdigest(),
                reflected_sha256=hashlib.sha256(reflected).hexdigest(),
                identity=facing(p, f, np.eye(3)),
                reflection=facing(p, f, np.diag([-1., 1., 1.])),
                scope="Local triangle facing relative to inverse-transpose normals. "
                      "glTF front-face winding changes with the transform determinant. "
                      "No renderer, culling or WEB behavior is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
