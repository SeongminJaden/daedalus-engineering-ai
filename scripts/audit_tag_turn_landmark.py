"""Compare a material coordinate on a rigid root-pivot tag across two GLBs."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import tag_turn_pivot_offset as control

channel = control.channel
tag = channel.tag


def trajectory(blob, uv):
    doc, raw = tag.parse(blob)
    nodes = doc["nodes"]
    root, = [i for i, n in enumerate(nodes) if n.get("name") == "tag17-pivot"]
    pivot = nodes[root]
    child, = pivot["children"]
    node = nodes[child]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    tracks = [c["target"] for c in doc["animations"][0]["channels"]
              if c["target"].get("node") in (root, child)]
    if (root not in roots or child in roots or node.get("name") != tag.TAG
            or any(root in n.get("children", []) or
                   (i != root and child in n.get("children", [])) for i, n in enumerate(nodes))
            or tracks != [{"node": root, "path": "rotation"}]
            or any(k in n for n in (pivot, node) for k in ("matrix", "scale", "skin"))
            or "rotation" in node):
        raise ValueError("Unsupported tag hierarchy or animation")
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    if prim.get("mode", 4) != 4 or "targets" in prim or "extensions" in prim:
        raise ValueError("Expected uncompressed rigid triangles")
    attr = prim["attributes"]
    positions = tag.accessor(doc, raw, attr["POSITION"], 5126, "VEC3", 3, "<f4")
    coords = tag.accessor(doc, raw, attr["TEXCOORD_0"], 5126, "VEC2", 2, "<f4")
    idx = prim["indices"]
    component = doc["accessors"][idx]["componentType"]
    dtype = {5121: "u1", 5123: "<u2", 5125: "<u4"}[component]
    faces = tag.accessor(doc, raw, idx, component, "SCALAR", 1, dtype).reshape(-1, 3)
    if len(positions) != len(coords) or np.max(faces) >= len(coords) or not np.isfinite(coords).all():
        raise ValueError("Invalid tag geometry")
    # The archived landmark uses trimesh's bottom-left texture origin.
    target = np.array([uv[0], 1-uv[1]])
    points = []
    for face in faces:
        a, b, c = coords[face].astype(float)
        basis = np.column_stack((b-a, c-a))
        if abs(np.linalg.det(basis)) < 1e-12:
            continue
        u, v = np.linalg.solve(basis, target-a)
        if min(1-u-v, u, v) >= -1e-9:
            points.append(np.array([1-u-v, u, v]) @ positions[face])
    if not points or not np.allclose(points, points[0], rtol=0, atol=1e-9):
        raise ValueError("Missing or ambiguous UV landmark")
    return channel.sample(blob).apply(points[0]+node.get("translation", [0]*3)) + pivot.get("translation", [0]*3)


def audit(candidate):
    source = tag.build()
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(source) != receipt["candidate_sha256"]:
        raise ValueError("Unexpected tag source")
    a, b = [trajectory(blob, receipt["landmark_uv"]) for blob in (source, candidate)]
    pa, pb = [tag.project(p, **receipt["camera"])[0] for p in (a, b)]
    if not np.allclose(np.linalg.norm(pa[::2]-pa[0], axis=1), receipt["projected_landmark_shift_px"],
                       atol=1e-7, rtol=0):
        raise ValueError("Source landmark mismatch")
    return dict(schema="daedalus.tag_landmark.v1", source_sha256=tag.sha(source),
                candidate_sha256=tag.sha(candidate), times_s=channel.TIMES.tolist(),
                error_mm=(1000*np.linalg.norm(a-b, axis=1)).tolist(),
                error_px=np.linalg.norm(pa-pb, axis=1).tolist(),
                scope="Geometric UV0 correspondence only. Texture content, rendering and visibility unverified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    args = parser.parse_args()
    blob = args.candidate.read_bytes() if args.candidate else control.shifted(tag.build(), .003)
    print(json.dumps(audit(blob), indent=2, allow_nan=False))
