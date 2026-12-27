"""Measure retessellation and a 3 µm bore contraction on one synthetic bushing."""
import json

import numpy as np

from scripts import review_workcell_bore_sections as review
from scripts import study_workcell_surface_retessellation as retess


def contract(blob, name, center, displacement_m=.000003):
    doc, binary = review.material.parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    index = prim["attributes"]["POSITION"]
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    if (acc["componentType"] != 5126 or acc["type"] != "VEC3" or acc.get("byteOffset", 0)
            or "byteStride" in view or view["buffer"] != 0):
        raise ValueError("Expected packed float positions")
    start = view.get("byteOffset", 0)
    positions = np.frombuffer(binary, dtype="<f4", count=acc["count"]*3, offset=start).reshape(-1, 3).copy()
    radial = positions[:, [0, 2]].astype(float)-np.asarray(center)[[0, 2]]
    radius = np.linalg.norm(radial, axis=1)
    mask = (radius > .0098) & (radius < .0102)
    if not mask.any():
        raise ValueError("No inner wall vertices")
    positions[np.ix_(mask, [0, 2])] -= (radial[mask]/radius[mask, None]*displacement_m).astype("<f4")
    raw = bytearray(binary)
    raw[start:start+positions.nbytes] = positions.tobytes()
    acc.update(min=positions.min(axis=0).tolist(), max=positions.max(axis=0).tolist())
    return review.material.encode(doc, bytes(raw))


def audit():
    source, _ = review.material.build()
    name = review.material.texture.bank.NAMES[0]
    doc, binary = review.material.parse(source)
    p = review.material.binding(doc, binary, name)[0].reshape(-1, 3).astype(float)
    center = (p.min(axis=0)+p.max(axis=0))/2
    candidate = retess.retessellate(source, name)
    fault = contract(candidate, name, center)
    rows = {}
    for label, blob in (("subdivided", candidate), ("contracted", fault)):
        result = review.compare(source, blob)
        rows[label] = dict(candidate_sha256=result["candidate_sha256"], sections=result["nodes"][name])
    return dict(schema="daedalus.workcell_bore_section_control.v1", source_sha256=review.material.digest(source),
                node=name, controls=rows, scope="One authored bushing. The contracted inner wall is "
                "a synthetic fault. Three sections do not certify full-depth clearance.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
