"""Check the local OBJ spool's UV corners and diffuse image against the GLB."""
import hashlib
import io
import json
import subprocess
import sys

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha


def object_arrays(obj, name):
    vertex_count = 0
    start, uv_start, active = None, None, False
    positions, uv, faces = [], [], []
    for line in obj.splitlines():
        if line.startswith("o "):
            active = line[2:].strip() == name
            if active:
                if start is not None:
                    raise ValueError("Duplicate object")
                start, uv_start = vertex_count, len(uv)
        elif line.startswith("v "):
            if active:
                positions.append([float(v) for v in line.split()[1:4]])
            vertex_count += 1
        elif line.startswith("vt "):
            uv.append([float(v) for v in line.split()[1:3]])
        elif line.startswith("f ") and active:
            corners = [c.split("/") for c in line.split()[1:]]
            if len(corners) != 3 or any(len(c) < 2 or not c[1] for c in corners):
                raise ValueError("Expected textured triangles")
            faces.append([[int(c[0])-1-start, int(c[1])-1] for c in corners])
    if start is None or not positions or not uv or not faces:
        raise ValueError("Missing textured object")
    positions, uv, faces = np.array(positions), np.array(uv), np.array(faces)
    if (faces[:,:,0] < 0).any() or faces[:,:,0].max() >= len(positions):
        raise ValueError("Invalid position indices")
    return positions, uv, faces, start, uv_start


def compare_corners(source, positions, uv, faces):
    sf = np.asarray(source.faces)
    if len(sf) != len(faces):
        raise ValueError("Changed spool triangle count")
    expected_pos = np.asarray(source.vertices)[sf]
    expected_uv = np.asarray(source.visual.uv)[sf]
    actual_pos = positions[faces[:,:,0]]
    indices = faces[:,:,1]
    valid = (indices >= 0) & (indices < len(uv))
    delta = np.abs(uv[indices[valid]] - expected_uv[valid])
    return dict(triangles=len(sf), max_position_error_m=float(np.max(np.linalg.norm(actual_pos-expected_pos,axis=2))),
                invalid_uv_corners=int((~valid).sum()), valid_uv_corners=int(valid.sum()),
                max_valid_uv_error=float(delta.max()) if delta.size else None)


def index_control(source, positions, uv, faces, vertex_start, uv_start):
    original = compare_corners(source, positions, uv, faces)
    # Test the specific hypothesis that texture references use the global
    # vertex offset. This is a local correction control for this object only.
    if not np.array_equal(faces[:,:,1], faces[:,:,0] + vertex_start):
        return dict(original=original, correction=None)
    shift = vertex_start - uv_start
    repaired = faces.copy()
    repaired[:,:,1] -= shift
    return dict(original=original, correction=dict(subtracted_index_offset=shift,
                result=compare_corners(source, positions, uv, repaired)))


def compare_image(source, encoded):
    with Image.open(io.BytesIO(encoded)) as image:
        a = np.asarray(source.convert("RGBA"))
        b = np.asarray(image.convert("RGBA"))
    if a.shape != b.shape:
        return dict(same_shape=False, identical=False)
    delta = np.abs(a.astype(np.int16)-b.astype(np.int16))
    return dict(same_shape=True, identical=bool(not delta.any()), max_channel_error=int(delta.max()))


def worker():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    spool = scene.geometry["label-roll-spool"]
    obj, files = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    positions, uv, faces, vertex_start, uv_start = object_arrays(obj, "label-roll-spool")
    mtl = files["material.mtl"].decode()
    section = mtl.split("newmtl synthetic-spool-direction", 1)[1].split("newmtl ", 1)[0]
    texture = [line.split(maxsplit=1)[1] for line in section.splitlines() if line.startswith("map_Kd ")]
    if len(texture) != 1:
        raise ValueError("Missing unique diffuse texture")
    image = compare_image(spool.visual.material.baseColorTexture, files[texture[0]])
    return dict(schema="daedalus.label_roll_obj_texture.v1", source_sha256=SOURCE_SHA,
                obj_sha256=hashlib.sha256(obj.encode()).hexdigest(), texture_file=texture[0],
                texture_sha256=hashlib.sha256(files[texture[0]]).hexdigest(),
                corners=index_control(spool, positions, uv, faces, vertex_start, uv_start), image=image,
                scope="Local spool face-corner UVs, a hypothetical index-offset control, and decoded diffuse pixels. "
                      "Does not measure rendered appearance, mipmaps, PBR equivalence or service output.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
