"""Examine roller bridge sites and search a decoded GLB for pin-sized shells."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
import trimesh


HALF_WINDOW_M = np.array([.025, .035, .0015])
MIN_EXTENT_M, MAX_EXTENT_M = .0025, .020


def box_candidates(triangles, centers, half_window=HALF_WINDOW_M):
    """Zero broad-phase hits proves absence of triangle surfaces in the box."""
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    return [int(np.all((hi >= c - half_window) & (lo <= c + half_window), axis=1).sum())
            for c in centers]


def shell_candidates(scene, digits):
    matches = []
    shell_count = 0
    for mesh in scene.dump():
        mesh.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=digits)
        for shell in mesh.split(only_watertight=False, repair=False):
            shell_count += 1
            dims = shell.extents
            if np.all(dims >= MIN_EXTENT_M) and np.all(dims <= MAX_EXTENT_M):
                matches.append(dict(mesh=mesh.metadata.get("name"),
                                    center_m=shell.bounds.mean(axis=0).tolist(),
                                    extents_mm=(dims * 1000).tolist(), faces=len(shell.faces)))
    return shell_count, sorted(matches, key=lambda row: row["center_m"])


def inspect(path, centers):
    blob = path.read_bytes()
    length = struct.unpack_from("<I", blob, 12)[0]
    raw = json.loads(blob[20:20 + length])
    scene = trimesh.load_scene(path, process=False)
    counts = box_candidates(scene.to_mesh().triangles, centers)
    shell_count, matches = shell_candidates(scene, 7)
    matches_by_precision = {}
    for digits in (6, 8):
        _, trial = shell_candidates(scene, digits)
        matches_by_precision[str(digits)] = [r["mesh"] for r in trial]
    return dict(sha256=hashlib.sha256(blob).hexdigest(), raw_meshes=len(raw["meshes"]),
                raw_primitives=sum(len(m["primitives"]) for m in raw["meshes"]),
                raw_pin_meshes=[m["name"] for m in raw["meshes"] if m.get("name", "").startswith("pin-")],
                candidate_triangles_per_site=counts, empty_sites=counts.count(0),
                primitive_local_shells_at_7_digits=shell_count,
                shell_candidates_at_7_digits=matches, candidate_names_by_precision=matches_by_precision)


def compare(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    centers = np.array([[x, y, z] for x, y, _ in manifest["anchors"]["roller"]["bounds_centers_m"]
                        for z in (.0025, -.4025)])
    source = inspect(directory / "workcell.glb", centers)
    if source["sha256"] != manifest["sha256"]:
        raise ValueError("Source digest differs from manifest")
    return dict(job=400, window_half_extents_xyz_m=HALF_WINDOW_M.tolist(),
                shell_extent_interval_m=[MIN_EXTENT_M, MAX_EXTENT_M],
                centers_xyz_m=centers.tolist(), source=source,
                export=inspect(directory / "workcell_glb.low.glb", centers))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2))
