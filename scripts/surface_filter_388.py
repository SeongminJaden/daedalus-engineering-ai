"""Isolate texture resolution from the archived job 388 planar coordinate error."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.paired_surface_388 import ARCHIVE
from scripts.surface_checker_388 import textured_surface, uv_probes
from scripts.surface_coordinates_388 import metrics


def linear(rgb):
    c = rgb / 255.
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4)


def encode(c):
    return np.where(c <= .0031308, 12.92*c, 1.055*c**(1/2.4) - .055)


def bilinear(image, uv):
    """Sample at texel centres with repeat wrapping and a single mip level."""
    height, width = image.shape[:2]
    xy = uv * [width, -height] - .5
    x, y = np.floor(xy).astype(int).T
    fx, fy = (xy - np.floor(xy)).T[:, :, None]
    def row(j):
        return (1-fx)*image[j % height, x % width] + fx*image[j % height, (x+1) % width]
    return (1-fy)*row(y) + fy*row(y+1)


def score(image, probes, factor):
    # Invert the original material's 0.4 multiplier before reading the ramps.
    raw = bilinear(image, probes[:, 3:]) * factor / .4
    rg = encode(np.clip(raw, 0, 1))
    rows = np.column_stack((probes[:, :3], rg[:, 0], 1-rg[:, 1]))
    return dict(**metrics(rows), clipped_sites=int(np.any(raw > 1, axis=1).sum()))


def factor(blob):
    if blob[:4] != b"glTF" or blob[16:20] != b"JSON":
        raise ValueError("Expected GLB with JSON header")
    doc = json.loads(blob[20:20+int.from_bytes(blob[12:16], "little")])
    mesh, = doc["meshes"]
    primitive, = mesh["primitives"]
    material = doc["materials"][primitive["material"]]["pbrMetallicRoughness"]
    info = material["baseColorTexture"]
    if ("COLOR_0" in primitive["attributes"] or info.get("texCoord", 0) or info.get("extensions")
            or any("uri" in entry for key in ("buffers", "images") for entry in doc.get(key, []))):
        raise ValueError("Expected embedded, unmodified first UV set without vertex colours")
    return material.get("baseColorFactor", [1.] * 4)[:2]


def box_codes(rgb, size):
    small = np.stack([np.asarray(Image.fromarray(c.astype('float32')).resize(size, Image.Resampling.BOX))
                      for c in rgb.transpose(2, 0, 1)], axis=-1)
    return np.rint(255 * encode(small)).astype(np.uint8)


def compare(source, returned, *, candidate=False):
    record = json.loads(ARCHIVE.read_bytes())
    for name, blob in (("source", source), ("returned", returned)):
        if (name == "source" or not candidate) and sha256(blob).hexdigest() != record[name]["sha256"]:
            raise ValueError(f"Unexpected job 388 {name}")
    source_rg, returned_rg = factor(source), factor(returned)
    a, original = textured_surface(source)
    b, export = textured_surface(returned)
    source_uv = np.asarray(list(uv_probes(a)))
    web_uv = np.asarray(list(uv_probes(b)))
    if source_uv.shape != (289, 5) or not np.array_equal(source_uv[:, :2], web_uv[:, :2]):
        raise ValueError("Unmatched grid")
    size = export.shape[1], export.shape[0]
    rgb = linear(original[:, :, :2])
    reduced = linear(box_codes(rgb, size))
    return dict(schema="daedalus.surface_filter.v1", probes=len(source_uv),
                source_sha256=record["source"]["sha256"], returned_sha256=sha256(returned).hexdigest(),
                matches_web_388=sha256(returned).hexdigest() == record["returned"]["sha256"],
                source_factor_rg=source_rg, returned_factor_rg=returned_rg, matched_size_px=list(size),
                source=score(rgb, source_uv, source_rg), local_box=score(reduced, source_uv, source_rg),
                returned=score(linear(export[:, :, :2]), web_uv, returned_rg))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("returned", type=Path)
    parser.add_argument("--candidate", action="store_true", help="Allow a different output digest")
    args = parser.parse_args()
    print(json.dumps(compare(args.source.read_bytes(), args.returned.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
