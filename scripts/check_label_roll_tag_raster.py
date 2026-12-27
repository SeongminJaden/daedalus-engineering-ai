"""Orthographic local tag raster control for OBJ texture-index repair."""
import hashlib
import io
import json
import subprocess
import sys

import numpy as np
from PIL import Image
import trimesh

from scripts.check_label_roll_obj_index_repair import NAMES, rewrite
from scripts.check_label_roll_obj_perception import sample
from scripts.check_label_roll_obj_texture import compare_corners, object_arrays
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha


def raster(vertices, faces, corner_uv, face_valid, image, size=160):
    """Rasterize the fixed tag plane in world X/Z with nearest clamped texels."""
    xy = np.asarray(vertices)[:, [0, 2]]
    lo, hi = xy.min(axis=0), xy.max(axis=0)
    if np.any(hi <= lo) or size <= 0:
        raise ValueError("Degenerate raster plane")
    axis = (np.arange(size)+.5)/size
    xx, yy = np.meshgrid(axis, axis)
    points = np.stack((xx, yy), axis=-1)*(hi-lo)+lo
    pixels = np.zeros((size,size,3), dtype=np.int16)
    covered = np.zeros((size,size), dtype=bool)
    known = np.zeros_like(covered)
    for face, uv, valid in zip(faces, corner_uv, face_valid, strict=True):
        triangle = xy[face]
        basis = np.column_stack((triangle[1]-triangle[0], triangle[2]-triangle[0]))
        if abs(np.linalg.det(basis)) < 1e-15:
            raise ValueError("Degenerate projected triangle")
        bary = np.linalg.solve(basis, (points-triangle[0]).reshape(-1,2).T).T.reshape(size,size,2)
        weights = np.concatenate((1-bary.sum(axis=-1,keepdims=True), bary), axis=-1)
        inside = (weights >= -1e-10).all(axis=-1) & ~covered
        covered |= inside
        if valid:
            pixels[inside] = sample(weights[inside] @ uv, image)
            known |= inside
    return pixels, known, covered


def score(reference, observed):
    a, ak, ac = reference
    b, bk, bc = observed
    if not np.array_equal(ac, bc):
        raise ValueError("Changed projected coverage")
    both = ak & bk
    delta = np.abs(a[both]-b[both])
    return dict(covered_pixels=int(bc.sum()), known_pixels=int(bk.sum()),
                unknown_pixels=int((bc & ~bk).sum()),
                changed_known_pixels=int((delta.max(axis=-1)>0).sum()) if delta.size else 0,
                max_channel_error=int(delta.max()) if delta.size else None)


def worker():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    obj, files = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    offsets = {}
    for name in NAMES:
        pos, _, _, vstart, ustart = object_arrays(obj, name)
        offsets[name] = (vstart, ustart, len(pos))
    fixed = rewrite(obj, offsets)
    tag = scene.geometry["tag17"]
    mtl = files["material.mtl"].decode().split("newmtl material_4\n",1)[1].split("newmtl ",1)[0]
    texture, = [line.split(maxsplit=1)[1] for line in mtl.splitlines() if line.startswith("map_Kd ")]
    with Image.open(io.BytesIO(files[texture])) as image:
        output_image = image.copy()
    reference = raster(tag.vertices, tag.faces, tag.visual.uv[tag.faces],
                       np.ones(len(tag.faces),dtype=bool), tag.visual.material.baseColorTexture)
    results = {}
    for label, text in (("original",obj),("corrected",fixed)):
        pos, uv, faces, _, _ = object_arrays(text, "tag17")
        check = compare_corners(tag, pos, uv, faces)
        if check["max_position_error_m"] > 2e-8:
            raise ValueError("Changed tag face order")
        indices = faces[:,:,1]
        valid = ((indices >= 0) & (indices < len(uv))).all(axis=1)
        corner_uv = uv[np.clip(indices, 0, len(uv)-1)]
        # Use the source geometry for both images to isolate texture addressing.
        observed = raster(tag.vertices, tag.faces, corner_uv, valid, output_image)
        results[label] = score(reference, observed)
    return dict(schema="daedalus.label_roll_tag_raster.v1", source_sha256=SOURCE_SHA,
                original_obj_sha256=hashlib.sha256(obj.encode()).hexdigest(),
                corrected_obj_sha256=hashlib.sha256(fixed.encode()).hexdigest(),
                resolution_px=[160,160], results=results,
                scope="Local orthographic X/Z tag plane, nearest clamped diffuse texels at pixel centers. "
                      "Unknown UV faces remain unknown. No lighting, detector, camera calibration or service output.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
