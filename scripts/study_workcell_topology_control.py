"""Test welded surface invariants on a retessellated bushing and a missing face."""
import json

import numpy as np

from scripts import review_workcell_surface_topology as review
from scripts import study_workcell_surface_retessellation as retess
from scripts import preflight_app_input_limits as app_limits


def remove_face(blob, name):
    doc, binary = review.material.parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    faces = review.material.texture.accessor(doc, binary, prim["indices"], 5125, "SCALAR", 1, "<u4")
    if len(faces) < 6 or len(faces) % 3:
        raise ValueError("Expected indexed triangles")
    indices = faces[3:].astype("<u4").reshape(-1)
    raw = bytearray(binary)
    raw.extend(bytes(-len(raw) % 4))
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=indices.nbytes))
    raw.extend(indices.tobytes())
    prim["indices"] = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view, componentType=5125, count=len(indices), type="SCALAR",
                                 min=[int(indices.min())], max=[int(indices.max())]))
    doc["buffers"][0]["byteLength"] = len(raw)
    return review.material.encode(doc, bytes(raw))


def audit():
    source, _ = review.material.build()
    name = review.material.texture.bank.NAMES[0]
    subdivided = retess.retessellate(source, name)
    cut = remove_face(subdivided, name)
    rows = {}
    for label, candidate in (("subdivided", subdivided), ("missing_face", cut)):
        result = review.compare(source, candidate)
        limits = app_limits.audit(candidate)
        rows[label] = dict(candidate_sha256=result["candidate_sha256"], node=result["nodes"][name],
                           app_input_limits={k: limits[k] for k in ("triangle_instances", "conservative_pixels",
                                                                   "within_conservative_limits")},
                           changed_nodes=[n for n, r in result["nodes"].items() if r["invariant_changes"]])
    return dict(schema="daedalus.workcell_topology_control.v1", source_sha256=review.material.digest(source),
                node=name, weld_grid_m=review.topology.WELD_M, controls=rows,
                scope="Synthetic subdivision and removal of one triangle. Welded invariants detect "
                      "this opening without certifying geometry, clearance or service behavior.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
