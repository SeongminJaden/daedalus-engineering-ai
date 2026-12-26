"""Measure a reversible packed-position sidecar for the pinned workcell."""
import hashlib
import json
import struct

import numpy as np

from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse, encode
from scripts.screen_complex_bushing_quantization import quantize

SOURCE = "complex-workcell-002.glb"
HEADER = struct.Struct("<4sBH32s")
ENTRY = struct.Struct("<II6d")


def positions_view(doc, data, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    size = acc["count"] * 12
    start = view.get("byteOffset", 0)
    if (acc["componentType"] != 5126 or acc["type"] != "VEC3"
            or acc.get("byteOffset", 0) or acc.get("normalized", False)
            or "sparse" in acc or view["buffer"] != 0
            or view.get("byteStride", 12) != 12 or view["byteLength"] != size
            or start + size > len(data)):
        raise ValueError("Unsupported position layout")
    return np.frombuffer(data, dtype="<f4", count=acc["count"]*3,
                         offset=start).reshape(-1, 3)


def indices(doc):
    result = []
    for node in doc["nodes"]:
        if node.get("name", "").startswith("bushing-"):
            if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
                raise ValueError("Expected identity bushing")
            primitive, = doc["meshes"][node["mesh"]]["primitives"]
            result.append(primitive["attributes"]["POSITION"])
    if len(result) != 36 or len(set(result)) != 36:
        raise ValueError("Unexpected bushing roster")
    return result


def pack_values(values, bits):
    shifts = np.arange(bits-1, -1, -1, dtype=np.uint16)
    return np.packbits(((values.reshape(-1, 1).astype(np.uint16) >> shifts) & 1)
                       .astype(np.uint8).reshape(-1)).tobytes()


def unpack_values(raw, count, bits):
    values = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[:count*bits]
    if len(values) != count*bits:
        raise ValueError("Truncated position values")
    shifts = np.arange(bits-1, -1, -1, dtype=np.uint16)
    return (values.reshape(-1, bits).astype(np.uint16) << shifts).sum(axis=1)


def pack(raw, bits):
    if bits not in (12, 14):
        raise ValueError("Unregistered precision")
    doc, binary = parse(raw)
    roster = indices(doc)
    result = bytearray(HEADER.pack(b"DPOS", bits, len(roster), hashlib.sha256(raw).digest()))
    for index in roster:
        pos = positions_view(doc, binary, index).astype(float)
        low, high = pos.min(axis=0), pos.max(axis=0)
        if not np.isfinite(pos).all() or np.any(high <= low):
            raise ValueError("Invalid position bounds")
        q = np.rint((pos-low)/(high-low)*(2**bits-1))
        result.extend(ENTRY.pack(index, len(pos), *low, *high))
        result.extend(pack_values(q, bits))
    return bytes(result) + hashlib.sha256(result).digest()


def restore(raw, sidecar):
    if (len(sidecar) < HEADER.size + 32
            or hashlib.sha256(sidecar[:-32]).digest() != sidecar[-32:]):
        raise ValueError("Invalid sidecar checksum")
    sidecar = sidecar[:-32]
    if len(sidecar) < HEADER.size:
        raise ValueError("Truncated header")
    magic, bits, count, digest = HEADER.unpack_from(sidecar)
    doc, binary = parse(raw)
    roster = indices(doc)
    if (magic != b"DPOS" or bits not in (12, 14) or count != len(roster)
            or digest != hashlib.sha256(raw).digest()):
        raise ValueError("Source or header mismatch")
    data = bytearray(binary)
    offset = HEADER.size
    for expected in roster:
        if offset + ENTRY.size > len(sidecar):
            raise ValueError("Truncated entry")
        index, n, *bounds = ENTRY.unpack_from(sidecar, offset)
        offset += ENTRY.size
        pos = positions_view(doc, data, expected)
        size = (n*3*bits+7)//8
        if index != expected or n != len(pos) or offset + size > len(sidecar):
            raise ValueError("Invalid entry")
        low, high = np.array(bounds[:3]), np.array(bounds[3:])
        if not np.isfinite(bounds).all() or np.any(high <= low):
            raise ValueError("Invalid bounds")
        q = unpack_values(sidecar[offset:offset+size], n*3, bits).reshape(-1, 3)
        pos[:] = low + q/(2**bits-1)*(high-low)
        doc["accessors"][index]["min"] = pos.min(axis=0).tolist()
        doc["accessors"][index]["max"] = pos.max(axis=0).tolist()
        offset += size
    if offset != len(sidecar):
        raise ValueError("Trailing sidecar data")
    return encode(doc, bytes(data))


def audit():
    raw = source_bytes(SOURCE)
    doc, binary = parse(raw)
    original_bytes = sum(positions_view(doc, binary, i).nbytes for i in indices(doc))
    rows = []
    for bits in (12, 14):
        sidecar = pack(raw, bits)
        reconstructed = restore(raw, sidecar)
        reference, _ = quantize(raw, bits)
        if reconstructed != reference:
            raise ValueError("Packed reconstruction differs from precision control")
        rows.append(dict(bits=bits, position_float32_bytes=original_bytes,
                         sidecar_bytes=len(sidecar), sidecar_sha256=hashlib.sha256(sidecar).hexdigest(),
                         reconstructed_sha256=hashlib.sha256(reconstructed).hexdigest(),
                         position_storage_ratio=len(sidecar)/original_bytes))
    return dict(schema="daedalus.packed_positions.v1", source=SOURCE,
                source_sha256=hashlib.sha256(raw).hexdigest(), cases=rows,
                scope="Packed bushing positions only, with source GLB required for reconstruction. "
                      "Ratios include sidecar metadata and exclude the source, other geometry, "
                      "transport and runtime overhead. Not a standalone GLB codec or service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
