"""Compare UV reflection and reversed texel addressing on the pinned workcell tag."""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import audit_tag_turn_orientation as orientation

tag = orientation.tag


def compare(rgb, reverse_u, reverse_storage):
    """Nearest samples at all texel centers. No resampling or image file writes."""
    h, w, _ = rgb.shape
    cols = np.arange(w)
    if reverse_u:
        cols = w - 1 - cols
    if reverse_storage:
        cols = w - 1 - cols
    mismatch = np.any(rgb != rgb[:, cols], axis=2)
    return dict(reverse_u=reverse_u, reverse_storage=reverse_storage,
                changed=int(mismatch.sum()), fraction=float(mismatch.mean()))


def report():
    source = tag.build()
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/tag-orientation-v1.json").read_bytes())
    if (tag.sha(source) != receipt["source_sha256"]
            or tag.sha(orientation.mirror(source)) != receipt["candidate_sha256"]):
        raise ValueError("Changed workcell or reflection control")
    doc, raw = tag.parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == tag.TAG]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    material = doc["materials"][prim["material"]]["pbrMetallicRoughness"]
    tex = doc["textures"][material["baseColorTexture"]["index"]]
    view = doc["bufferViews"][doc["images"][tex["source"]]["bufferView"]]
    start = view.get("byteOffset", 0)
    pixels = np.asarray(Image.open(io.BytesIO(raw[start:start+view["byteLength"]])).convert("RGB"))
    return dict(schema="daedalus.tag_reflection_control.v1", source_sha256=tag.sha(source),
                reflection_sha256=receipt["candidate_sha256"], texels=int(np.prod(pixels.shape[:2])),
                cases=[compare(pixels, u, storage) for u in (False, True) for storage in (False, True)],
                scope="Offline RGB addressing at source texel centers. Reversed storage is hypothetical. "
                      "No rendering, decoding of tag identity, or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
