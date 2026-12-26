"""Draw local texture controls for the instanced synthetic workcell."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from scripts import audit_web_uv_seams as seams
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_texture_encoding as images
from scripts import screen_web_uv_camera as camera
from scripts import screen_web_uv_weld as weld
from scripts import screen_web_bushing_instances as instances

SIZE = 192


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def geometry(blob, name):
    doc, data = seams.parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    if any(k in node for k in ("matrix", "rotation", "scale")):
        raise ValueError("Unsupported target transform")
    p, uv, _ = seams.node_arrays(doc, data, name)
    return p+np.asarray(node.get("translation", [0, 0, 0])), uv


def audit():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    shared, _ = instances.instance(base)
    unsafe, _ = weld.weld(base, "position")
    name = bank.bank.NAMES[1]
    p, uv = geometry(base, name)
    ps, us = geometry(shared, name)
    pu, uu = geometry(unsafe, name)
    image = images.image_at(base)
    if not np.array_equal(p, pu):
        raise ValueError("Unsafe control changed geometry")
    gap, label = 8, 24
    canvas = Image.new("RGB", (4*(SIZE+gap)+gap, 3*(SIZE+label+gap)+gap), (24, 28, 34))
    draw = ImageDraw.Draw(canvas)
    rows = []
    for row, direction in enumerate(camera.VIEWS):
        ref, mask = camera.render(p, uv, image, direction, SIZE, frame=p)
        good, mg = camera.render(ps, us, images.image_at(shared), direction, SIZE, frame=p)
        bad, mb = camera.render(pu, uu, image, direction, SIZE, frame=p)
        if not np.array_equal(mask, mg) or not np.array_equal(mask, mb):
            raise ValueError("Raster coverage changed")
        error = np.abs(ref-bad).mean(axis=2)
        good_error = np.abs(ref-good).mean(axis=2)
        # Red heat map, saturated at 64 encoded RGB levels.
        heat = np.zeros_like(ref)
        heat[:, :, 0] = np.minimum(error/64*255, 255)
        panels = (ref, good, bad, heat)
        labels = ("Source", "Shared mesh", "Position-only weld", "Weld error (0-64)")
        for col, (panel, title) in enumerate(zip(panels, labels, strict=True)):
            x, y = gap+col*(SIZE+gap), gap+row*(SIZE+label+gap)
            pixels = np.clip(panel, 0, 255).astype(np.uint8)
            pixels[~mask] = (24, 28, 34)
            canvas.paste(Image.fromarray(pixels), (x, y+label))
            draw.text((x, y+3), title, fill=(235, 238, 242))
        rows.append(dict(direction=list(direction), visible_pixels=int(mask.sum()),
                         max_shared_rgb_error=float(good_error[mask].max()),
                         changed_unsafe_pixels=int((error[mask] > 1e-6).sum()),
                         max_unsafe_rgb_error=float(error[mask].max())))
    stream = io.BytesIO()
    canvas.save(stream, format="PNG", optimize=False)
    png = stream.getvalue()
    report = dict(schema="daedalus.web_instance_visual.v1", node=name,
                  base_sha256=sha(base), shared_sha256=sha(shared), unsafe_sha256=sha(unsafe),
                  png_sha256=sha(png), rows=rows,
                  scope="Unlit orthographic texture raster of one isolated synthetic bushing. "
                        "The position-only weld is an unsafe local control. No WEB output is shown.")
    return png, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    png, report = audit()
    with args.output.open("xb") as f:
        f.write(png)
    print(json.dumps(report, indent=2, allow_nan=False))
