"""Compare attribute-aware and position-only welding on a synthetic textured GLB."""
import hashlib
import json

import numpy as np

from scripts import audit_web_uv_seams as seams
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts.prepare_animated_slide import encode, parse


def weld(blob, mode):
    if mode not in ("position_uv", "position"):
        raise ValueError("Unknown weld key")
    doc, binary = parse(blob)
    raw = bytearray(binary)

    def append(array, component, kind):
        raw.extend(bytes(-len(raw) % 4))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=array.nbytes))
        raw.extend(array.tobytes())
        index = len(doc["accessors"])
        flat = array.reshape(len(array), -1)
        doc["accessors"].append(dict(bufferView=view, componentType=component, type=kind,
                                     count=len(array), min=flat.min(axis=0).tolist(),
                                     max=flat.max(axis=0).tolist()))
        return index

    counts = []
    for name in bank.bank.NAMES[:12]:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        attrs = primitive["attributes"]
        if set(attrs) != {"POSITION", "TEXCOORD_0"}:
            raise ValueError("Unsupported vertex attributes")
        p = bank.accessor(doc, binary, attrs["POSITION"], 5126, "VEC3", 3, "<f4")
        uv = bank.accessor(doc, binary, attrs["TEXCOORD_0"], 5126, "VEC2", 2, "<f4")
        f = bank.accessor(doc, binary, primitive["indices"], 5125, "SCALAR", 1, "<u4")
        key = np.column_stack((p, uv)) if mode == "position_uv" else p
        _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        primitive["attributes"] = dict(POSITION=append(p[first], 5126, "VEC3"),
                                       TEXCOORD_0=append(uv[first], 5126, "VEC2"))
        primitive["indices"] = append(inverse[f].astype("<u4"), 5125, "SCALAR")
        counts.append(dict(node=name, before=len(p), after=len(first)))
    doc["buffers"][0]["byteLength"] = len(raw)
    return compact.compact(encode(doc, bytes(raw))), counts


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    rows = []
    for mode in ("position_uv", "position"):
        candidate, counts = weld(base, mode)
        samples = seams.compare(base, candidate)
        rows.append(dict(mode=mode, bytes=len(candidate), bytes_saved=len(base)-len(candidate),
                         sha256=hashlib.sha256(candidate).hexdigest(), vertices=counts,
                         max_rgb_error=max(r["max_rgb_error"] for r in samples),
                         max_seam_rgb_error=max(r["max_seam_rgb_error"] or 0 for r in samples)))
    return dict(schema="daedalus.web_uv_weld.v1", source_sha256=manifest["glb_sha256"],
                base_sha256=hashlib.sha256(base).hexdigest(), base_bytes=len(base), rows=rows,
                scope="Exact position and UV keys on 12 synthetic textured bushings. "
                      "Position-only welding is a deliberately unsafe control. Triangle order and "
                      "positions are checked and bilinear RGB sampled at centroids and edge midpoints. "
                      "No WEB optimization or renderer result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
