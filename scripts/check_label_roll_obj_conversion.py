"""Local GLB-to-OBJ geometry control for the synthetic label-roll workcell."""
import argparse
import hashlib
import io
import json
import subprocess
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.prepare_animated_slide import parse

TOL_M = 2e-8


def signatures(faces):
    return np.unique(np.sort(faces, axis=1), axis=0, return_counts=True)


def compare_meshes(a, b):
    vertices, inverse = np.unique(np.asarray(a.vertices), axis=0, return_inverse=True)
    distance, nearest = cKDTree(vertices).query(np.asarray(b.vertices), k=1)
    good = np.all(distance[b.faces] <= TOL_M, axis=1)
    x, nx = signatures(inverse[a.faces])
    y, ny = signatures(nearest[b.faces[good]])
    dtype = np.dtype((np.void, x.dtype.itemsize * x.shape[1]))
    xv, yv = x.view(dtype).ravel(), y.view(dtype).ravel()
    _, ix, iy = np.intersect1d(xv, yv, return_indices=True)
    matched = int(np.minimum(nx[ix], ny[iy]).sum())
    return dict(source_triangles=int(nx.sum()), obj_triangles=int(ny.sum()),
                matched_triangles=matched, source_unmatched=int(nx.sum())-matched,
                obj_unmatched=len(b.faces)-matched, unmatched_vertices=int((distance > TOL_M).sum()),
                max_vertex_distance_m=float(distance.max()), tolerance_m=TOL_M,
                max_bounds_error_m=float(np.max(np.abs(a.bounds-b.bounds))))


def worker():
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    doc, _ = parse(source)
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    # The exporter evaluates rest transforms. No animation is played.
    obj, companions = trimesh.exchange.obj.export_obj(
        scene, include_normals=False, include_color=False, include_texture=True,
        return_texture=True, write_texture=False, digits=8, header=None)
    restored = trimesh.load_scene(io.BytesIO(obj.encode()), file_type="obj",
                                  process=False, group_material=False)
    comparison = compare_meshes(scene.to_geometry(), restored.to_geometry())
    return dict(schema="daedalus.label_roll_obj_control.v1", source_sha256=SOURCE_SHA,
                obj_sha256=hashlib.sha256(obj.encode()).hexdigest(), obj_bytes=len(obj.encode()),
                geometry=comparison, source_animation_clips=len(doc.get("animations", [])),
                obj_animation_clips=0, companion_files=sorted(companions),
                scope="Local trimesh rest-geometry conversion with OBJ materials enabled. "
                      "Triangle matching maps vertices within 0.02 µm and ignores winding. "
                      "OBJ has no native animation. Material fidelity and service conversion are unmeasured.")


def run():
    proc = subprocess.run([sys.executable, "-m", "scripts.check_label_roll_obj_conversion", "--worker"],
                          capture_output=True, text=True, check=True, timeout=120)
    return json.loads(proc.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    print(json.dumps(worker() if args.worker else run(), indent=2, allow_nan=False))
