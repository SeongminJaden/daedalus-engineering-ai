"""Independently check the restricted packed workcell's glTF layout and geometry."""
import copy
import hashlib
import json

import numpy as np

from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import build

SOURCE_SHA = "a5b37892c60d847442b121ba7822c3db0d16162dbe26457aafc39075c2d31fa0"
EXT = "KHR_mesh_quantization"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def audit(source, candidate):
    if digest(source) != SOURCE_SHA:
        raise ValueError("Unregistered source")
    old, original = parse(source)
    doc, binary = parse(candidate)
    if doc.get("extensionsUsed") != [EXT] or doc.get("extensionsRequired") != [EXT]:
        raise ValueError("Missing required quantization extension")
    if len(doc["buffers"]) != 1 or doc["buffers"][0]["byteLength"] > len(binary):
        raise ValueError("Invalid buffer")
    if len(doc["bufferViews"]) != len(old["bufferViews"]):
        raise ValueError("Buffer view count changed")

    targets = {}
    normalized = copy.deepcopy(doc)
    for ni, node in enumerate(doc["nodes"]):
        if not node.get("name", "").startswith("bushing-"):
            continue
        original_node = old["nodes"][ni]
        if any(k in original_node for k in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Expected identity source node")
        if {k: v for k, v in node.items() if k not in ("translation", "scale")} != original_node:
            raise ValueError("Unexpected node fields")
        translation = np.asarray(node["translation"], dtype=float)
        scale = np.asarray(node["scale"], dtype=float)
        if (translation.shape != (3,) or scale.shape != (3,) or not np.isfinite(translation).all()
                or not np.isfinite(scale).all() or not (scale > 0).all() or not (scale == scale[0]).all()):
            raise ValueError("Invalid quantization transform")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        ai = primitive["attributes"]["POSITION"]
        accessor = doc["accessors"][ai]
        vi = accessor["bufferView"]
        if vi in targets or sum(a.get("bufferView") == vi for a in doc["accessors"]) != 1:
            raise ValueError("Shared target view")
        targets[vi] = (ai, translation, scale)
        normalized["nodes"][ni] = copy.deepcopy(original_node)
        normalized["accessors"][ai] = copy.deepcopy(old["accessors"][ai])
    if len(targets) != 36:
        raise ValueError("Expected 36 targets")

    spans = []
    max_error = 0.
    for vi, view in enumerate(doc["bufferViews"]):
        ov = old["bufferViews"][vi]
        start, length = view.get("byteOffset", 0), view["byteLength"]
        if view["buffer"] != 0 or start < 0 or start % 4 or length <= 0 or start + length > doc["buffers"][0]["byteLength"]:
            raise ValueError("Invalid buffer view range")
        mutable = {"byteOffset", "byteLength"} | ({"byteStride"} if vi in targets else set())
        if {k: v for k, v in view.items() if k not in mutable} != {
                k: v for k, v in ov.items() if k not in mutable}:
            raise ValueError("Unexpected buffer view fields")
        spans.append((start, start + length))
        raw = binary[start:start + length]
        old_start = ov.get("byteOffset", 0)
        old_raw = original[old_start:old_start + ov["byteLength"]]
        if vi in targets:
            ai, translation, scale = targets[vi]
            a = doc["accessors"][ai]
            oa = old["accessors"][ai]
            if {k: v for k, v in a.items() if k not in ("componentType", "min", "max")} != {
                    k: v for k, v in oa.items() if k not in ("componentType", "min", "max")}:
                raise ValueError("Unexpected accessor fields")
            if (a["componentType"] != 5123 or a["type"] != "VEC3" or a.get("normalized", False)
                    or a.get("byteOffset", 0) or "sparse" in a or view.get("byteStride") != 8
                    or length != a["count"] * 8 or a["count"] != oa["count"]):
                raise ValueError("Invalid packed position layout")
            q = np.frombuffer(raw, dtype="<u2").reshape(-1, 4)
            if np.any(q[:, 3]) or a["min"] != q[:, :3].min(axis=0).tolist() or a["max"] != q[:, :3].max(axis=0).tolist():
                raise ValueError("Invalid position bounds or padding")
            xyz = np.frombuffer(old_raw, dtype="<f4").reshape(-1, 3)
            error = float(np.linalg.norm(translation + q[:, :3] * scale - xyz, axis=1).max())
            if not np.isfinite(error) or error > 1e-6:
                raise ValueError("Position error exceeds 1 micrometre")
            max_error = max(max_error, error)
        elif raw != old_raw:
            raise ValueError("Unrelated buffer data changed")
        normalized["bufferViews"][vi] = copy.deepcopy(ov)
    if any(end > next_start for (_, end), (next_start, _) in zip(sorted(spans), sorted(spans)[1:])):
        raise ValueError("Overlapping buffer views")
    if {k: v for k, v in doc["buffers"][0].items() if k != "byteLength"} != {
            k: v for k, v in old["buffers"][0].items() if k != "byteLength"}:
        raise ValueError("Unexpected buffer fields")
    normalized["buffers"][0]["byteLength"] = old["buffers"][0]["byteLength"]
    del normalized["extensionsUsed"], normalized["extensionsRequired"]
    if normalized != old:
        raise ValueError("Unrelated document metadata changed")
    return dict(schema="daedalus.packed_workcell_layout.v1", source_sha256=digest(source),
                candidate_sha256=digest(candidate), targets=len(targets), views=len(spans),
                max_position_error_um=max_error * 1e6, required_extension=EXT,
                scope="Local layout and source comparison only. Service compatibility is unverified.")


if __name__ == "__main__":
    from scripts.pack_workcell_bushing_positions import pack
    source, _ = build()
    candidate, _ = pack(source)
    print(json.dumps(audit(source, candidate), indent=2, allow_nan=False))
