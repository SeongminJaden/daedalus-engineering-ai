"""Compare manual WEB 400 PDF readings with the original delivered payload."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import parse

ROOT = Path("artifacts/beta/complex-workcell-001")
PAIRS = (
    ("workcell.glb", "7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b"),
    ("workcell_glb.low.glb", "89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1"),
)


def measure(blob):
    doc, buf = parse(blob)
    images = []
    for img in doc.get("images", []):
        view = doc["bufferViews"][img["bufferView"]]
        start = view.get("byteOffset", 0)
        data = buf[start:start+view["byteLength"]]
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            images.append(dict(bytes=len(data), pixels=image.width*image.height))
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    world = scene.to_mesh()
    return dict(sha256=hashlib.sha256(blob).hexdigest(), file_bytes=len(blob),
                triangles=len(world.faces), position_entries=len(world.vertices),
                exact_xyz=len(np.unique(world.vertices, axis=0)), images=images,
                image_bytes=sum(i["bytes"] for i in images))


def report():
    rows = []
    for path, pin in PAIRS:
        data = (ROOT/path).read_bytes()
        if hashlib.sha256(data).hexdigest() != pin:
            raise ValueError("Changed WEB 400 pair")
        rows.append(measure(data))
    pdf = dict(triangles=[167370,50656], vertices=[83908,25417], image_bytes=[536,1845])
    reductions = {k:100*(1-rows[1][k]/rows[0][k]) for k in
                  ("file_bytes","triangles","position_entries","exact_xyz","image_bytes")}
    return dict(job=400, reviewed="2026-12-28", pdf=pdf, source=rows[0], delivered=rows[1],
                reduction_pct=reductions,
                scope="Manual report readings. Decoded scene entries count seams and instances. "
                      "Exact XYZ merges positions globally regardless of material. "
                      "Neither count measures resident GPU memory.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
