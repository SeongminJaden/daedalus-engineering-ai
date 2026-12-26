"""Pack registered synthetic workcell bushing positions using KHR_mesh_quantization."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build

EXTENSION = "KHR_mesh_quantization"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def pack(source):
    reference, _ = build()
    if sha(source) != sha(reference):
        raise ValueError("Only the pinned synthetic animated workcell is supported")
    doc, binary = parse(source)
    if len(doc["buffers"]) != 1 or doc.get("extensionsRequired") or doc.get("extensionsUsed"):
        raise ValueError("Unsupported buffer or extensions")
    targets = {}
    for node in doc["nodes"]:
        if not node.get("name", "").startswith("bushing-"):
            continue
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children", "skin", "extensions")):
            raise ValueError("Expected identity bushing nodes")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        ai = primitive["attributes"]["POSITION"]
        accessor = doc["accessors"][ai]
        vi = accessor["bufferView"]
        view = doc["bufferViews"][vi]
        if (vi in targets or accessor["componentType"] != 5126 or accessor["type"] != "VEC3"
                or accessor.get("byteOffset", 0) or accessor.get("normalized") or "sparse" in accessor
                or view.get("byteStride", 12) != 12 or view["byteLength"] != accessor["count"] * 12
                or view["buffer"] != 0 or sum(a.get("bufferView") == vi for a in doc["accessors"]) != 1):
            raise ValueError("Unsupported bushing position layout")
        targets[vi] = (node, accessor)
    if len(targets) != 36:
        raise ValueError("Expected 36 bushings")
    out = bytearray()
    max_error = 0.
    for vi, view in enumerate(doc["bufferViews"]):
        if view["buffer"] != 0 or view.get("extensions"):
            raise ValueError("Unsupported buffer view")
        start = view.get("byteOffset", 0)
        raw = binary[start:start + view["byteLength"]]
        if len(raw) != view["byteLength"]:
            raise ValueError("Truncated buffer view")
        if vi in targets:
            node, accessor = targets[vi]
            xyz = np.frombuffer(raw, dtype="<f4").reshape(-1, 3).astype(float)
            low, high = xyz.min(axis=0), xyz.max(axis=0)
            scale = float(max(high - low) / 65535)
            if not np.isfinite(scale) or scale <= 0:
                raise ValueError("Invalid position range")
            q = np.rint((xyz - low) / scale).clip(0, 65535).astype("<u2")
            restored = low + q.astype(float) * scale
            max_error = max(max_error, float(np.linalg.norm(restored - xyz, axis=1).max()))
            padded = np.zeros((len(q), 4), dtype="<u2")
            padded[:, :3] = q
            raw = padded.tobytes()
            node.update(translation=low.tolist(), scale=[scale] * 3)
            accessor.update(componentType=5123, min=q.min(axis=0).tolist(), max=q.max(axis=0).tolist())
            view["byteStride"] = 8
        out.extend(b"\0" * (-len(out) % 4))
        view["byteOffset"], view["byteLength"] = len(out), len(raw)
        out.extend(raw)
    doc["buffers"][0]["byteLength"] = len(out)
    doc["extensionsUsed"] = [EXTENSION]
    doc["extensionsRequired"] = [EXTENSION]
    candidate = encode(doc, bytes(out))
    return candidate, dict(source_sha256=sha(source), candidate_sha256=sha(candidate),
                           source_bytes=len(source), candidate_bytes=len(candidate),
                           bytes_saved=len(source) - len(candidate), packed_bushings=len(targets),
                           max_position_error_um=max_error * 1e6, required_extension=EXTENSION,
                           scope="Local synthetic encoding. Decoder support and service processing are unverified.")


def decode_for_review(source, packed):
    """Verify the restricted encoding and reconstruct a standard float GLB for local checks."""
    expected, _ = pack(source)
    if sha(packed) != sha(expected):
        raise ValueError("Not the registered packed output")
    original, original_bin = parse(source)
    doc, binary = parse(packed)
    decoded = copy.deepcopy(original)
    data = bytearray(original_bin)
    targets = {}
    for node in doc["nodes"]:
        if node.get("name", "").startswith("bushing-"):
            primitive, = doc["meshes"][node["mesh"]]["primitives"]
            ai = primitive["attributes"]["POSITION"]
            a = doc["accessors"][ai]
            targets[a["bufferView"]] = (node, ai)
    for vi, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        raw = binary[start:start + view["byteLength"]]
        old_view = original["bufferViews"][vi]
        old_start = old_view.get("byteOffset", 0)
        if vi not in targets:
            if raw != original_bin[old_start:old_start + old_view["byteLength"]]:
                raise ValueError("Unrelated buffer view changed")
            continue
        node, ai = targets[vi]
        a = doc["accessors"][ai]
        if a["componentType"] != 5123 or view.get("byteStride") != 8:
            raise ValueError("Unsupported packed position layout")
        q = np.frombuffer(raw, dtype="<u2").reshape(-1, 4)[:, :3].astype(float)
        xyz = (np.asarray(node["translation"]) + q * np.asarray(node["scale"])).astype("<f4")
        if len(xyz) != a["count"]:
            raise ValueError("Position count mismatch")
        data[old_start:old_start + old_view["byteLength"]] = xyz.tobytes()
        decoded["accessors"][ai].update(min=xyz.min(axis=0).tolist(), max=xyz.max(axis=0).tolist())
    return encode(decoded, bytes(data))


def audit():
    from scripts.review_workcell_motion_camera_quality import audit as quality
    source, _ = build()
    packed, report = pack(source)
    decoded = decode_for_review(source, packed)
    result = quality(decoded)
    return dict(schema="daedalus.workcell_bushing_packing.v1", encoding=report,
                decoded_sha256=sha(decoded), decoded_quality=result,
                scope="Local packed bytes and float-decoded geometry checks. "
                      "External decoder and service compatibility remain unverified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="Optional local output GLB")
    args = p.parse_args()
    blob, report = pack(build()[0])
    if args.output:
        with args.output.open("xb") as out:
            out.write(blob)
    print(json.dumps(audit(), indent=2, allow_nan=False))
