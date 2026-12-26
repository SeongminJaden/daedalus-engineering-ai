"""Screen texture encodings on the synthetic textured workcell bank."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as texture
from scripts.prepare_animated_slide import encode, parse

OPTIONS = (("png", 256), ("jpeg90", 256), ("jpeg70", 256), ("png", 128), ("png", 64))
MAX_PATCH_MAE = 12.
MIN_EDGE_RETENTION = .8
MAX_SIGNED_EDGE_MAE = 12.


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def target_image(doc):
    node, = [n for n in doc["nodes"] if n.get("name") == texture.bank.NAMES[0]]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    material = doc["materials"][primitive["material"]]
    tex = doc["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    return tex["source"]


def image_at(blob):
    doc, data = parse(blob)
    image = doc["images"][target_image(doc)]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(data[start:start+view["byteLength"]])) as img:
        return img.convert("RGB")


def encode_option(base, codec, width):
    if (codec, width) not in OPTIONS:
        raise ValueError("Unregistered encoding")
    doc, data = parse(base)
    image = image_at(base)
    if image.size != (256, 128):
        raise ValueError("Unexpected source texture dimensions")
    if width != 256:
        image = image.resize((width, width//2), Image.Resampling.BOX)
    stream = io.BytesIO()
    if codec == "png":
        image.save(stream, format="PNG", optimize=False)
        mime = "image/png"
    else:
        image.save(stream, format="JPEG", quality=int(codec[4:]), subsampling=0, optimize=False)
        mime = "image/jpeg"
    payload = stream.getvalue()
    data += bytes(-len(data) % 4)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(payload)))
    data += payload
    target = doc["images"][target_image(doc)]
    target.update(bufferView=view, mimeType=mime)
    doc["buffers"][0]["byteLength"] = len(data)
    return compact.compact(encode(doc, data))


def quality(reference, candidate):
    a = np.asarray(reference.convert("RGB"), dtype=float)
    if reference.size != (256, 128):
        raise ValueError("Unexpected reference dimensions")
    b = np.asarray(candidate.convert("RGB").resize(reference.size, Image.Resampling.BILINEAR), dtype=float)
    rows = []
    for y in range(0, 128, 16):
        for x in range(0, 256, 16):
            # Include the next row and column so sector-boundary edges are scored.
            aa, bb = a[y:y+17, x:x+17], b[y:y+17, x:x+17]
            ga, gb = aa.mean(axis=2), bb.mean(axis=2)
            ea = sum(np.abs(np.diff(ga, axis=i)).sum() for i in (0, 1))
            eb = sum(np.abs(np.diff(gb, axis=i)).sum() for i in (0, 1))
            signed = [np.abs(np.diff(ga, axis=i)-np.diff(gb, axis=i)) for i in (0, 1)]
            rows.append(dict(x=x, y=y, mae=float(np.abs(aa-bb).mean()),
                             signed_edge_mae=float(sum(e.sum() for e in signed)/sum(e.size for e in signed)),
                             edge_retention=float(eb/ea) if ea > 1e-9 else None))
    if not any(r["edge_retention"] is not None for r in rows):
        raise ValueError("Reference texture has no measurable edges")
    return dict(max_patch_mae=max(r["mae"] for r in rows),
                min_edge_retention=min(r["edge_retention"] for r in rows if r["edge_retention"] is not None),
                max_signed_edge_mae=max(r["signed_edge_mae"] for r in rows),
                mean_rgb_error=float(np.abs(a-b).mean()))


def geometry_and_other_images_equal(a, b):
    sa, sb = compact.geometry_signature(a), compact.geometry_signature(b)
    ia, ib = sa.pop("images"), sb.pop("images")
    da, _ = parse(a)
    db, _ = parse(b)
    target = target_image(da)
    return sa == sb and len(ia) == len(ib) and all(x == y for i,(x,y) in enumerate(zip(ia, ib)) if i != target) \
        and da["materials"] == db["materials"] and da["textures"] == db["textures"]


def audit():
    source, manifest = texture.bank.choose.export.candidate()
    bank = texture.bank.build(source, 12)
    base = compact.compact(texture.build(bank))
    reference = image_at(base)
    rows = []
    for codec, width in OPTIONS:
        blob = encode_option(base, codec, width)
        if not geometry_and_other_images_equal(base, blob):
            raise ValueError("Encoding changed geometry or unrelated images")
        metrics = quality(reference, image_at(blob))
        passes = (metrics["max_patch_mae"] <= MAX_PATCH_MAE and metrics["min_edge_retention"] >= MIN_EDGE_RETENTION
                  and metrics["max_signed_edge_mae"] <= MAX_SIGNED_EDGE_MAE)
        rows.append(dict(codec=codec, width=width, bytes=len(blob), sha256=digest(blob),
                         bytes_saved=len(base)-len(blob), **metrics, passes=passes))
    eligible = [r for r in rows if r["passes"] and r["bytes_saved"] > 0]
    selected = min(eligible, key=lambda r:r["bytes"]) if eligible else None
    return dict(schema="daedalus.web_texture_encoding.v1", source_sha256=manifest["glb_sha256"],
                compact_source_sha256=digest(base), compact_source_bytes=len(base),
                max_patch_mae_limit=MAX_PATCH_MAE, min_edge_retention_limit=MIN_EDGE_RETENTION,
                max_signed_edge_mae_limit=MAX_SIGNED_EDGE_MAE,
                rows=rows, selected=selected["codec"]+"_"+str(selected["width"]) if selected else None,
                scope="Encoded RGB patch and edge screens on one synthetic texture. The comparison "
                      "preserves geometry and other images. No WEB optimizer or detector is measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit()
    if args.output:
        matches = [r for r in report["rows"] if r["codec"]+"_"+str(r["width"]) == report["selected"]]
        if len(matches) != 1:
            raise ValueError("No smaller eligible encoding")
        row = matches[0]
        source, _ = texture.bank.choose.export.candidate()
        base = compact.compact(texture.build(texture.bank.build(source, 12)))
        blob = encode_option(base, row["codec"], row["width"])
        if digest(blob) != row["sha256"]:
            raise ValueError("Candidate identity changed")
        with args.output.open("xb") as file:
            file.write(blob)
    print(json.dumps(report, indent=2, allow_nan=False))
