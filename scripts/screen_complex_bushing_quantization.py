"""Model position quantization on registered workcell bushings."""
import hashlib
import json

import numpy as np

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse, encode
from scripts.screen_complex_pin_ellipse import compare

BITS = (10, 12, 14, 16)


def quantize(raw, bits):
    if type(bits) is not int or bits not in BITS:
        raise ValueError("Unregistered bit depth")
    doc, binary = parse(raw)
    data = bytearray(binary)
    accessors = set()
    max_shift = 0.
    count = 0
    for node in doc["nodes"]:
        if not node.get("name", "").startswith("bushing-"):
            continue
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Expected identity bushing node")
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        idx = primitive["attributes"]["POSITION"]
        if idx in accessors:
            raise ValueError("Shared position accessor")
        if sum(p.get("attributes", {}).get("POSITION") == idx
               for mesh in doc["meshes"] for p in mesh["primitives"]) != 1:
            raise ValueError("Position accessor used by another primitive")
        if sum(n.get("mesh") == node["mesh"] for n in doc["nodes"]) != 1:
            raise ValueError("Mesh used by another node")
        accessors.add(idx)
        acc = doc["accessors"][idx]
        view = doc["bufferViews"][acc["bufferView"]]
        if (acc["componentType"] != 5126 or acc["type"] != "VEC3" or acc.get("byteOffset", 0)
                or acc.get("normalized", False) or "sparse" in acc or view["buffer"] != 0
                or view.get("byteStride", 12) != 12 or view["byteLength"] != acc["count"] * 12):
            raise ValueError("Unexpected position layout")
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        for j, other in enumerate(doc["bufferViews"]):
            if j == acc["bufferView"] or other["buffer"] != view["buffer"]:
                continue
            other_start = other.get("byteOffset", 0)
            if max(start, other_start) < min(end, other_start + other["byteLength"]):
                raise ValueError("Overlapping position buffer view")
        positions = np.frombuffer(data, dtype="<f4", count=acc["count"] * 3,
                                  offset=view.get("byteOffset", 0)).reshape(-1, 3)
        original = positions.astype(float)
        low, high = original.min(axis=0), original.max(axis=0)
        if np.any(high <= low):
            raise ValueError("Degenerate position bounds")
        steps = 2**bits - 1
        positions[:] = low + np.rint((original-low)/(high-low)*steps)/steps*(high-low)
        max_shift = max(max_shift, float(np.linalg.norm(positions-original, axis=1).max()))
        acc["min"], acc["max"] = positions.min(axis=0).tolist(), positions.max(axis=0).tolist()
        count += 1
    if count != 36:
        raise ValueError("Unexpected bushing roster")
    return encode(doc, bytes(data)), max_shift


def screen():
    cases = []
    for name, sha in PINS.items():
        raw = source_bytes(name)
        for bits in BITS:
            candidate, shift = quantize(raw, bits)
            result = compare(name, candidate)
            cases.append(dict(source=name, source_sha256=sha, bits_per_axis=bits,
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                maximum_vertex_shift_um=shift*1e6,
                unresolved_sections=len(result["unresolved_sections"]),
                summaries=result["summaries"]))
    return dict(schema="daedalus.complex_bushing_quantization.v1", cases=cases,
                scope="Synthetic per-accessor uniform position rounding on bushings only. "
                      "GLB positions remain float32. This is not a codec, compression ratio, "
                      "WEB result or APP result. Ellipse signs are sampled, not continuous contact.")


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, allow_nan=False))
