"""Compare local OBJ UV sampling against source diffuse pixels on two objects."""
import hashlib
import io
import json
import subprocess
import sys

import numpy as np
from PIL import Image
import trimesh

from scripts.check_label_roll_obj_index_repair import NAMES, rewrite
from scripts.check_label_roll_obj_texture import object_arrays
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha

WEIGHTS = np.array([[.2, .3, .5], [.5, .2, .3], [.3, .5, .2]])


def sample(uv, image):
    """Nearest texel with clamped UVs, OBJ bottom-left origin."""
    pixels = np.asarray(image.convert("RGB"))
    h, w = pixels.shape[:2]
    u, v = np.clip(uv[..., 0], 0, 1), np.clip(uv[..., 1], 0, 1)
    x = np.minimum((u * w).astype(int), w-1)
    y = np.minimum(((1-v) * h).astype(int), h-1)
    return pixels[y, x].astype(np.int16)


def compare(source, positions, uv, faces, image):
    source_faces = np.asarray(source.faces)
    if len(source_faces) != len(faces):
        raise ValueError("Changed face count")
    error = np.linalg.norm(positions[faces[:,:,0]] - np.asarray(source.vertices)[source_faces], axis=2)
    if error.max() > 2e-8:
        raise ValueError("Changed face order or positions")
    indices = faces[:,:,1]
    valid = ((indices >= 0) & (indices < len(uv))).all(axis=1)
    src_uv = np.einsum("sc,fcd->fsd", WEIGHTS, np.asarray(source.visual.uv)[source_faces[valid]])
    out_uv = np.einsum("sc,fcd->fsd", WEIGHTS, uv[indices[valid]])
    a = sample(src_uv, source.visual.material.baseColorTexture)
    b = sample(out_uv, image)
    delta = np.abs(a-b)
    return dict(faces=len(faces), invalid_faces=int((~valid).sum()),
                sampled_points=int(np.prod(a.shape[:-1])),
                changed_samples=int((delta.max(axis=-1)>0).sum()) if delta.size else 0,
                max_channel_error=int(delta.max()) if delta.size else None)


def worker():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    obj, files = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    offsets, images = {}, {}
    mtl = files["material.mtl"].decode()
    for name, material in zip(NAMES, ("synthetic-spool-direction", "material_4"), strict=True):
        pos, uv, _, vstart, ustart = object_arrays(obj, name)
        offsets[name] = (vstart, ustart, len(pos))
        section = mtl.split("newmtl " + material + "\n", 1)[1].split("newmtl ", 1)[0]
        texture, = [line.split(maxsplit=1)[1] for line in section.splitlines() if line.startswith("map_Kd ")]
        with Image.open(io.BytesIO(files[texture])) as image:
            images[name] = image.copy()
    fixed = rewrite(obj, offsets)
    results = {}
    for name in NAMES:
        source = scene.geometry[name]
        results[name] = {}
        for label, data in (("original", obj), ("corrected", fixed)):
            pos, uv, faces, _, _ = object_arrays(data, name)
            results[name][label] = compare(source, pos, uv, faces, images[name])
    return dict(schema="daedalus.label_roll_obj_pixel_control.v1", source_sha256=SOURCE_SHA,
                original_obj_sha256=hashlib.sha256(obj.encode()).hexdigest(),
                corrected_obj_sha256=hashlib.sha256(fixed.encode()).hexdigest(),
                samples_per_face=len(WEIGHTS), objects=results,
                scope="Local nearest-texel diffuse samples at three barycentric points per valid face. "
                      "UVs clamp to the image, with bottom-left origin. Invalid faces are excluded "
                      "from pixel comparisons. This is not a rendered image, detector evaluation or service result.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
