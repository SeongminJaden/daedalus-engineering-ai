"""Check oriented rest triangles in the local label-roll OBJ conversion."""
import hashlib
import io
import json
import subprocess
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from scripts.check_label_roll_obj_conversion import TOL_M
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha


def oriented(faces):
    """Canonical cyclic rotation, preserving orientation for distinct vertices."""
    first = np.argmin(faces, axis=1)
    return np.take_along_axis(faces, (first[:, None] + np.arange(3)) % 3, axis=1)


def overlap(a, b):
    x, nx = np.unique(a, axis=0, return_counts=True)
    y, ny = np.unique(b, axis=0, return_counts=True)
    dtype = np.dtype((np.void, x.dtype.itemsize * 3))
    _, ix, iy = np.intersect1d(x.view(dtype).ravel(), y.view(dtype).ravel(), return_indices=True)
    return int(np.minimum(nx[ix], ny[iy]).sum())


def compare(a, b):
    vertices, inverse = np.unique(np.asarray(a.vertices), axis=0, return_inverse=True)
    distance, nearest = cKDTree(vertices).query(np.asarray(b.vertices))
    if np.any(distance > TOL_M):
        raise ValueError("Returned vertex outside tolerance")
    src, dst = inverse[a.faces], nearest[b.faces]
    valid = lambda f: (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    av, bv = valid(src), valid(dst)
    x, y = oriented(src[av]), oriented(dst[bv])
    same = overlap(x, y)
    # Subtract matching orientations before counting reversals, including duplicates.
    rx, ry = oriented(src[av, ::-1]), y
    reverse_overlap = overlap(rx, ry)
    total = overlap(np.sort(src[av], axis=1), np.sort(dst[bv], axis=1))
    reversed_only = total - same
    return dict(source_triangles=len(src), obj_triangles=len(dst),
                source_degenerate=int((~av).sum()), obj_degenerate=int((~bv).sum()),
                unoriented_matches=total, same_winding=same,
                opposite_winding=reversed_only, reverse_overlap_upper_bound=reverse_overlap,
                unmatched_source=int(av.sum())-total, unmatched_obj=int(bv.sum())-total)


def worker():
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    obj, _ = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    restored = trimesh.load_scene(io.BytesIO(obj.encode()), file_type="obj", process=False, group_material=False)
    return dict(schema="daedalus.label_roll_obj_winding.v1", source_sha256=SOURCE_SHA,
                obj_sha256=hashlib.sha256(obj.encode()).hexdigest(), tolerance_m=TOL_M,
                geometry=compare(scene.to_geometry(), restored.to_geometry()),
                scope="Local rest triangles after nearest-vertex mapping. Winding is compared cyclically; "
                      "degenerate triangles are excluded. Opposite count is unoriented minus same-winding "
                      "matches. Does not verify shading normals, materials or service output.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2, allow_nan=False))
