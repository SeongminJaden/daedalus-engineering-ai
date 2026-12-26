"""Compare modeled mip memory and fixed-scale image detail on a pinned source."""
import hashlib
import io
import json

import numpy as np
from PIL import Image

from scripts.audit_app_stress_texture import reference
from scripts.prepare_animated_slide import parse
from scripts.screen_app_mip_residency import review
from scripts.plan_app_residency_controls import REPORT
from scripts.screen_app_source_allocations import source_row

SENSOR = 1024


def texture(blob):
    doc, data = parse(blob)
    materials = {p["material"] for m in doc["meshes"] for p in m["primitives"]}
    if len(materials) != 1:
        raise ValueError("Expected one source material")
    material = doc["materials"][materials.pop()]
    tex = doc["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    image = doc["images"][tex["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    if view["buffer"] != 0 or start+view["byteLength"] > len(data):
        raise ValueError("Invalid embedded texture")
    with Image.open(io.BytesIO(data[start:start+view["byteLength"]])) as im:
        if im.width*im.height > 4096**2:
            raise ValueError("Texture exceeds local pixel budget")
        return im.convert("RGB")


def measure(image, first_level, sensor=SENSOR):
    if type(first_level) is not int or first_level < 0 or type(sensor) is not int or sensor < 2:
        raise ValueError("Invalid mip or sensor size")
    w,h = image.size
    if min(w,h) < sensor or w != h or w & (w-1) or first_level >= w.bit_length():
        raise ValueError("Expected square power-of-two source and valid mip")
    reference_image = image.resize((sensor,sensor), Image.Resampling.BOX)
    size = max(1,w >> first_level)
    mip = image.resize((size,size), Image.Resampling.BOX)
    method = Image.Resampling.BOX if size >= sensor else Image.Resampling.BILINEAR
    sampled = mip.resize((sensor,sensor), method)
    a, b = np.asarray(reference_image,dtype=np.float32), np.asarray(sampled,dtype=np.float32)
    edge_error = sum(float(np.abs(np.diff(a,axis=i)-np.diff(b,axis=i)).sum(dtype=np.float64)) for i in (0,1))
    edge_channels = sum(np.diff(a,axis=i).size for i in (0,1))
    return dict(first_level=first_level, mip_dimensions=[size,size], sensor_dimensions=[sensor,sensor],
                mean_absolute_rgb_error=float(np.abs(a-b).mean()),
                mean_signed_edge_error=edge_error/edge_channels)


def audit():
    raw = REPORT.read_bytes()
    rows = json.loads(raw)["rows"]
    chosen = max(rows, key=lambda r:r["single_scene_bytes"])
    row = source_row(chosen["sha256"])
    blob = reference(row["name"])
    if hashlib.sha256(blob).hexdigest() != row["sha256"]:
        raise ValueError("Source digest mismatch")
    image = texture(blob)
    results = []
    for level in (0,1,2,3):
        model = review(row["sha256"], level)
        results.append(dict(modeled_texture_bytes=model["modeled_texture_bytes"],
                            modeled_scene_bytes=model["modeled_scene_bytes"], **measure(image,level)))
    return dict(schema="daedalus.app_mip_quality_control.v1", source_sha256=row["sha256"],
                source_file=row["name"], source_dimensions=list(image.size), rows=results,
                scope="Hypothetical RGBA8 residency and aligned encoded-RGB image-space detail "
                      "at a fixed 1024-pixel sensor. No rendering, UV registration, GPU or APP "
                      "execution is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
