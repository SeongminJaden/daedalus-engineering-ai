"""Verify a local OBJ texture-index correction on the pinned synthetic scene."""
import hashlib
import io
import json
import subprocess
import sys

import trimesh

from scripts.audit_obj_texture_indices import audit
from scripts.check_label_roll_obj_texture import object_arrays, compare_corners
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha

NAMES = ("label-roll-spool", "tag17")


def rewrite(obj, offsets):
    active = None
    output = []
    for line in obj.splitlines(keepends=True):
        if line.startswith("o "):
            active = line[2:].strip()
        if line.startswith("f ") and active in offsets:
            vertex_start, uv_start, count = offsets[active]
            corners = []
            for corner in line.split()[1:]:
                fields = corner.split("/")
                if len(fields) < 2 or not fields[1]:
                    raise ValueError("Missing texture reference")
                v, t = int(fields[0]), int(fields[1])
                if v != t or not vertex_start < v <= vertex_start + count:
                    raise ValueError("Unexpected exporter index pattern")
                fields[1] = str(v - vertex_start + uv_start)
                corners.append("/".join(fields))
            line = "f " + " ".join(corners) + "\n"
        output.append(line)
    return "".join(output)


def worker():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    obj, _ = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    offsets = {}
    for name in NAMES:
        transform, geometry = scene.graph.get(name)
        source = scene.geometry[geometry]
        positions, uv, _, vstart, ustart = object_arrays(obj, name)
        import numpy as np
        if (not np.allclose(transform, np.eye(4)) or len(positions) != len(source.vertices)
                or len(source.visual.uv) != len(positions)):
            raise ValueError("Unsupported object transform or vertex layout")
        offsets[name] = (vstart, ustart, len(positions))
    fixed = rewrite(obj, offsets)
    checks = {}
    for name in NAMES:
        pos, uv, faces, _, _ = object_arrays(fixed, name)
        checks[name] = compare_corners(scene.geometry[name], pos, uv, faces)
        if checks[name]["invalid_uv_corners"] or checks[name]["max_valid_uv_error"] > 1e-8:
            raise ValueError("Corrected UVs do not match source")
    after = audit(fixed)
    if any(r["invalid_corners"] for r in after["textured_objects"]):
        raise ValueError("Remaining invalid UV indices")
    return dict(schema="daedalus.label_roll_obj_index_repair.v1", source_sha256=SOURCE_SHA,
                original_obj_sha256=hashlib.sha256(obj.encode()).hexdigest(),
                corrected_obj_sha256=hashlib.sha256(fixed.encode()).hexdigest(),
                offsets=offsets, original=audit(obj), corrected=after, source_corner_checks=checks,
                scope="Local diagnostic rewrite of two pinned identity-transform objects. "
                      "No service output or rendered appearance was evaluated.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
